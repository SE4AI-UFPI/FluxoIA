import re
from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from core.models import (
    DecisaoGovernanca,
    EntrevistaProcesso,
    EtapaGovernanca,
    ExclusaoProcesso,
    FeedbackFluxoIA,
    OrigemVersaoBPMN,
    PapelUsuario,
    Processo,
    RevisaoGovernanca,
    StatusProcesso,
    TipoEventoProcesso,
    User,
    VersaoFluxoBPMN,
)
from core.services import historico_service, notificacao_service

RESPOSTAS_PADRAO: dict[str, str] = {
    'trigger': '',
    'activities': '',
    'areasInvolved': '',
    'sequence': '',
    'responsibles': '',
    'approvals': '',
    'rules': '',
    'fees': '',
    'exceptions': '',
    'documents': '',
    'systems': '',
    'completion': '',
}


def obter_respostas_iniciais() -> dict[str, str]:
    """Retorna as chaves das perguntas ativas cadastradas no banco ou as chaves padrão como fallback."""
    try:
        from core.models import PerguntaEntrevista
        chaves = list(PerguntaEntrevista.objects.filter(ativa=True).values_list('chave', flat=True))
        if chaves:
            return {chave: '' for chave in chaves}
    except Exception:
        pass
    return dict(RESPOSTAS_PADRAO)


STATUS_EXCLUSAO_PERMITIDOS = {
    StatusProcesso.RASCUNHO,
    StatusProcesso.EM_ENTREVISTA,
    StatusProcesso.EM_MODELAGEM,
    StatusProcesso.EM_AVALIACAO,
    StatusProcesso.AJUSTES_SOLICITADOS,
}

# Estados em que o autor ainda constrói/corrige o processo. A IA só pode gerar
# conteúdo BPMN aqui; ela nunca altera o estado de negócio do processo.
STATUS_PRE_VALIDACAO = frozenset(STATUS_EXCLUSAO_PERMITIDOS)

TRANSICOES_STATUS_USUARIO = {
    status_origem: set(STATUS_PRE_VALIDACAO)
    for status_origem in STATUS_PRE_VALIDACAO
}

ETAPA_POR_STATUS = {
    StatusProcesso.RASCUNHO: 1,
    StatusProcesso.EM_ENTREVISTA: 2,
    StatusProcesso.EM_MODELAGEM: 3,
    StatusProcesso.EM_AVALIACAO: 4,
    StatusProcesso.AJUSTES_SOLICITADOS: 4,
}


PARECER_MINIMO_DEVOLUCAO = 15
# Justificativa obrigatória para solicitar correção/ajustes ao responsável.
PARECER_MINIMO_CORRECAO = 15


def _usuarios_do_setor(*, processo: Processo, papel: str) -> list[User]:
    """Supervisores/coordenadores ativos que atuam no setor do processo."""
    candidatos = User.objects.filter(papel=papel, is_active=True)
    return [
        usuario
        for usuario in candidatos
        if processo.setor in _setores_escopo(usuario)
    ]


def _responsavel_do_processo(processo: Processo) -> User | None:
    return processo.responsavel or processo.criado_por


def setores_do_usuario(usuario: User) -> set[str]:
    """Setores em que o usuário atua (usado para atribuição e filtros)."""
    return _setores_escopo(usuario)


def _require_process_owner_or_admin(*, processo: Processo, usuario: User) -> None:
    if usuario.papel == PapelUsuario.ADMIN:
        return
    if usuario.pk in {processo.criado_por_id, processo.responsavel_id}:
        return
    raise PermissionDenied(
        'Apenas o responsável pelo mapeamento ou um administrador pode alterá-lo.'
    )


def _setores_escopo(usuario: User) -> set[str]:
    """Setor do usuário mais os setores vinculados pelo administrador."""
    return {s for s in [usuario.setor, *(usuario.setores_vinculados or [])] if s}


def _require_escopo_setor(*, usuario: User, processo: Processo, mensagem: str) -> None:
    """Supervisores e coordenadores só atuam nos setores do seu escopo."""
    if usuario.papel == PapelUsuario.ADMIN:
        return
    setores_escopo = _setores_escopo(usuario)
    if setores_escopo and processo.setor not in setores_escopo:
        raise PermissionDenied(mensagem)


def gerar_codigo_processo(setor: str) -> str:
    """Gera código único no formato BPMN-{SIGLA_SETOR}-{ANO}-{SEQUENCIAL:05d}."""
    partes = re.findall(r'[A-Za-z0-9]+', (setor or '').upper())
    sigla = partes[0][:6] if partes else 'GERAL'
    ano = timezone.now().year
    prefixo = f'BPMN-{sigla}-{ano}-'

    sequencial = Processo.objects.filter(codigo__startswith=prefixo).count() + 1
    codigo = f'{prefixo}{sequencial:05d}'
    while Processo.objects.filter(codigo=codigo).exists():
        sequencial += 1
        codigo = f'{prefixo}{sequencial:05d}'
    return codigo


def listar_processos(
    *,
    usuario: User,
    status: str | None = None,
    setor: str | None = None,
    busca: str | None = None,
) -> QuerySet[Processo]:
    """Lista processos aplicando regras de visibilidade RBAC e filtros."""
    qs = Processo.objects.select_related(
        'criado_por', 'responsavel', 'aprovado_por', 'publicado_por', 'entrevista',
    ).prefetch_related(
        'versoes_bpmn__gerado_por',
        'feedbacks_ia__autor',
        'revisoes_governanca__revisor',
    )
    qs = qs.exclude(status=StatusProcesso.EXCLUIDO)

    if usuario.papel == PapelUsuario.ADMIN:
        pass
    elif usuario.papel in (PapelUsuario.SUPERVISOR, PapelUsuario.COORDENADOR):
        setores_escopo = _setores_escopo(usuario)
        filtro_governanca = Q(criado_por=usuario)
        if setores_escopo:
            filtro_governanca |= Q(setor__in=setores_escopo)
        qs = qs.filter(filtro_governanca)
    else:
        filtro_usuario = Q(criado_por=usuario) | Q(responsavel=usuario)
        if usuario.setor:
            filtro_usuario |= Q(setor=usuario.setor)
        qs = qs.filter(filtro_usuario)

    if status:
        qs = qs.filter(status=status)

    if setor:
        qs = qs.filter(setor__icontains=setor)

    if busca:
        qs = qs.filter(Q(nome__icontains=busca) | Q(codigo__icontains=busca))

    return qs.distinct()


@transaction.atomic
def criar_processo(*, usuario: User, dados: dict) -> Processo:
    """Cria um Processo com código institucional e inicializa sua EntrevistaProcesso."""
    dados_limpos = dict(dados)
    dados_entrevista = dados_limpos.pop('entrevista', None) or {}
    responsavel = dados_limpos.pop('responsavel', None)

    _validar_atribuicao(usuario=usuario, responsavel=responsavel)

    secretaria = dados_limpos.get('secretaria') or usuario.secretaria or ''
    dados_limpos['secretaria'] = secretaria
    dados_limpos.setdefault('codigo', gerar_codigo_processo(dados_limpos['setor']))
    dados_limpos['responsavel'] = responsavel

    processo = Processo.objects.create(criado_por=usuario, **dados_limpos)

    respostas_base = obter_respostas_iniciais()
    respostas_iniciais = {**respostas_base, **(dados_entrevista.get('respostas') or {})}
    pergunta_idx = dados_entrevista.get('pergunta_atual_idx', 0)

    EntrevistaProcesso.objects.create(
        processo=processo,
        pergunta_atual_idx=pergunta_idx,
        respostas=respostas_iniciais,
    )

    historico_service.registrar_criacao(processo=processo, autor=usuario, atribuido=responsavel)
    if responsavel is not None:
        notificacao_service.notificar(
            destinatario=responsavel,
            titulo='Nova demanda atribuída a você',
            mensagem=(
                f'{usuario.nome} atribuiu a você o mapeamento do processo '
                f'"{processo.nome}" ({processo.setor}).'
            ),
            processo=processo,
        )

    return processo


def _validar_atribuicao(*, usuario: User, responsavel: User | None) -> None:
    """Somente supervisores/coordenadores atribuem demanda, e dentro do seu escopo."""
    if responsavel is None:
        return
    if usuario.papel not in (
        PapelUsuario.SUPERVISOR,
        PapelUsuario.COORDENADOR,
        PapelUsuario.ADMIN,
    ):
        raise PermissionDenied('Apenas supervisores ou coordenadores podem atribuir responsável.')
    if responsavel.papel == PapelUsuario.ADMIN:
        raise ValidationError({'responsavel': 'Administradores não executam mapeamentos.'})
    if usuario.papel == PapelUsuario.SUPERVISOR:
        setores = _setores_escopo(usuario)
        if setores and responsavel.setor not in setores:
            raise ValidationError(
                {'responsavel': 'O responsável deve pertencer aos setores que você supervisiona.'}
            )


@transaction.atomic
def atualizar_processo(*, processo: Processo, dados: dict, usuario: User) -> Processo:
    """Atualiza os dados do Processo e, opcionalmente, o progresso da EntrevistaProcesso."""
    _require_process_owner_or_admin(processo=processo, usuario=usuario)
    if processo.status in {
        StatusProcesso.AGUARDANDO_VALIDACAO,
        StatusProcesso.APROVADO,
        StatusProcesso.PUBLICADO,
        StatusProcesso.EXCLUIDO,
    }:
        raise ValidationError({'status': 'O processo não pode ser editado neste status.'})

    dados_limpos = dict(dados)
    dados_entrevista = dados_limpos.pop('entrevista', None)
    novo_status = dados_limpos.get('status', processo.status)
    if novo_status not in TRANSICOES_STATUS_USUARIO.get(processo.status, set()):
        raise ValidationError({'status': 'Transição de status não permitida nesta etapa do processo.'})

    etapa_solicitada = dados_limpos.get('etapa_atual', processo.etapa_atual)
    if not (1 <= etapa_solicitada <= ETAPA_POR_STATUS[novo_status]):
        raise ValidationError({'etapa_atual': 'A etapa deve corresponder ao status do processo.'})

    for campo, valor in dados_limpos.items():
        setattr(processo, campo, valor)
    processo.save()

    _registrar_alteracao(processo=processo, usuario=usuario, campos=dados_limpos)

    if dados_entrevista is not None:
        respostas_base = obter_respostas_iniciais()
        entrevista, _ = EntrevistaProcesso.objects.get_or_create(
            processo=processo,
            defaults={'respostas': dict(respostas_base)},
        )
        if 'pergunta_atual_idx' in dados_entrevista:
            entrevista.pergunta_atual_idx = dados_entrevista['pergunta_atual_idx']
        if 'respostas' in dados_entrevista and isinstance(dados_entrevista['respostas'], dict):
            entrevista.respostas = {
                **respostas_base,
                **(entrevista.respostas or {}),
                **dados_entrevista['respostas'],
            }
        entrevista.save()
        processo.entrevista = entrevista

    return processo


@transaction.atomic
def registrar_versao_bpmn(*, processo: Processo, usuario: User, dados: dict) -> VersaoFluxoBPMN:
    """Registra uma nova versão do fluxo BPMN e sincroniza metadados no Processo."""
    _require_process_owner_or_admin(processo=processo, usuario=usuario)
    if processo.status not in STATUS_EXCLUSAO_PERMITIDOS:
        raise ValidationError({'status': 'Não é possível alterar o BPMN após o envio para governança.'})

    numero_versao = dados.get('numero_versao') or processo.versao_atual or '1.0'
    versao = VersaoFluxoBPMN.objects.create(
        processo=processo,
        numero_versao=numero_versao,
        bpmn_xml=dados['bpmn_xml'],
        estrutura_json=dados.get('estrutura_json') or {},
        origem=dados.get('origem') or OrigemVersaoBPMN.IA,
        motivo_alteracao=dados.get('motivo_alteracao') or 'Geração inicial do fluxo BPMN',
        gerado_por=usuario,
    )

    processo.versao_atual = versao.numero_versao
    if processo.etapa_atual < 3:
        processo.etapa_atual = 3
    if processo.status in (
        StatusProcesso.RASCUNHO,
        StatusProcesso.EM_ENTREVISTA,
    ):
        processo.status = StatusProcesso.EM_MODELAGEM
    processo.save()

    return versao


@transaction.atomic
def registrar_ajuste_layout_bpmn(
    *,
    processo: Processo,
    usuario: User,
    bpmn_xml: str,
    motivo: str = '',
) -> VersaoFluxoBPMN:
    """Registra ajuste exclusivamente visual (layout/coordenadas) do BPMN.

    Mantém o número da versão funcional vigente e cria um registro de auditoria
    com autor, data/hora e motivo, sem gerar nova versão funcional.
    """
    _require_process_owner_or_admin(processo=processo, usuario=usuario)
    if processo.status not in STATUS_PRE_VALIDACAO:
        raise ValidationError(
            {
                'status': (
                    'Ajustes visuais só são permitidos antes do envio para validação '
                    '(Rascunho, Entrevista, Modelagem, Avaliação ou Correção Solicitada).'
                )
            }
        )

    ultima_versao = processo.versoes_bpmn.order_by('-criado_em').first()
    if ultima_versao is None:
        raise ValidationError(
            {'bpmn_xml': 'Gere uma versão BPMN antes de salvar ajustes de layout.'}
        )

    return registrar_versao_bpmn(
        processo=processo,
        usuario=usuario,
        dados={
            'numero_versao': ultima_versao.numero_versao,
            'bpmn_xml': bpmn_xml,
            'estrutura_json': ultima_versao.estrutura_json,
            'origem': OrigemVersaoBPMN.EDICAO_MANUAL,
            'motivo_alteracao': motivo or 'Ajuste visual de layout (sem alteração funcional)',
        },
    )


@transaction.atomic
def submeter_processo(*, processo: Processo, usuario: User, dados_feedback: dict) -> Processo:
    """Registra o feedback quantitativo da IA e submete o processo para validação do gestor."""
    _require_process_owner_or_admin(processo=processo, usuario=usuario)
    if processo.status not in (StatusProcesso.EM_AVALIACAO, StatusProcesso.AJUSTES_SOLICITADOS):
        raise ValidationError({'status': 'O processo precisa estar em avaliação antes do envio.'})

    ultima_versao = processo.versoes_bpmn.order_by('-criado_em').first()
    if ultima_versao is None:
        raise ValidationError({'bpmn_xml': 'Gere uma versão BPMN antes de submeter o processo.'})

    FeedbackFluxoIA.objects.create(
        processo=processo,
        versao_bpmn=dados_feedback.get('versao_bpmn') or ultima_versao,
        autor=usuario,
        representa_processo=dados_feedback['representa_processo'],
        nota_precisao_geral=dados_feedback.get('nota_precisao_geral', 5),
        nivel_edicao_necessario=dados_feedback['nivel_edicao_necessario'],
        clareza_entrevista=dados_feedback.get('clareza_entrevista', 5),
        problemas_identificados=dados_feedback.get('problemas_identificados') or [],
        observacoes=dados_feedback.get('observacoes') or '',
    )

    if not processo.codigo:
        processo.codigo = gerar_codigo_processo(processo.setor)

    processo.status = StatusProcesso.AGUARDANDO_VALIDACAO
    processo.etapa_atual = 4
    processo.submetido_em = timezone.now()
    processo.save()

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.ENVIO,
        descricao=f'Mapeamento concluído e enviado para homologação da supervisão por {usuario.nome}.',
        autor=usuario,
        metadados={'versao_bpmn': processo.versao_atual},
    )
    notificacao_service.notificar_varios(
        destinatarios=_usuarios_do_setor(processo=processo, papel=PapelUsuario.SUPERVISOR),
        titulo='Processo aguardando homologação',
        mensagem=(
            f'O processo "{processo.nome}" ({processo.setor}) foi enviado por {usuario.nome} '
            'e aguarda sua homologação.'
        ),
        processo=processo,
    )

    return processo


@transaction.atomic
def revisar_processo_governanca(
    *,
    processo: Processo,
    revisor: User,
    dados_revisao: dict,
) -> RevisaoGovernanca:
    """Registra a homologação técnica do supervisor (1ª etapa da governança).

    Homologar não valida: o processo segue automaticamente para a validação do
    coordenador. Solicitar correção exige justificativa e devolve a edição ao
    responsável pelo mapeamento.
    """
    if revisor.papel not in (PapelUsuario.SUPERVISOR, PapelUsuario.ADMIN):
        raise PermissionDenied('Apenas supervisores ou administradores podem revisar processos.')
    _require_escopo_setor(
        usuario=revisor,
        processo=processo,
        mensagem='Você só pode revisar processos pertencentes aos seus setores supervisionados.',
    )
    if processo.status != StatusProcesso.AGUARDANDO_VALIDACAO:
        raise ValidationError({'status': 'Somente processos aguardando validação podem ser revisados.'})

    decisao = dados_revisao['decisao']
    parecer = (dados_revisao.get('parecer') or '').strip()

    if decisao == DecisaoGovernanca.AJUSTES_SOLICITADOS and len(parecer) < PARECER_MINIMO_CORRECAO:
        raise ValidationError(
            {
                'parecer': (
                    'Descreva o que deve ser corrigido '
                    f'(mínimo de {PARECER_MINIMO_CORRECAO} caracteres).'
                )
            }
        )

    ultima_versao = processo.versoes_bpmn.order_by('-criado_em').first()

    revisao = RevisaoGovernanca.objects.create(
        processo=processo,
        versao_bpmn=dados_revisao.get('versao_bpmn') or ultima_versao,
        revisor=revisor,
        etapa=EtapaGovernanca.SUPERVISAO,
        decisao=decisao,
        parecer=parecer,
    )

    if decisao == DecisaoGovernanca.APROVADO:
        _homologar(processo=processo, revisor=revisor, parecer=parecer)
    elif decisao == DecisaoGovernanca.AJUSTES_SOLICITADOS:
        _solicitar_correcao(processo=processo, revisor=revisor, parecer=parecer)
    elif decisao == DecisaoGovernanca.REJEITADO:
        processo.status = StatusProcesso.RASCUNHO
        processo.etapa_atual = 1
        processo.aprovado_por = None
        processo.aprovado_em = None
        processo.save()
        historico_service.registrar(
            processo=processo,
            tipo=TipoEventoProcesso.CORRECAO,
            descricao=f'Processo devolvido para refazer por {revisor.nome}.',
            autor=revisor,
            metadados={'parecer': parecer},
        )
        _notificar_responsavel(
            processo=processo,
            titulo='Processo devolvido para refazer',
            mensagem=f'"{processo.nome}" foi devolvido para refazer por {revisor.nome}. {parecer}',
        )

    return revisao


def _homologar(*, processo: Processo, revisor: User, parecer: str) -> None:
    processo.status = StatusProcesso.APROVADO
    processo.aprovado_por = revisor
    processo.aprovado_em = timezone.now()
    processo.save()

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.HOMOLOGACAO,
        descricao=f'Processo homologado por {revisor.nome} e encaminhado ao coordenador.',
        autor=revisor,
        metadados={'parecer': parecer},
    )
    notificacao_service.notificar_varios(
        destinatarios=_usuarios_do_setor(processo=processo, papel=PapelUsuario.COORDENADOR),
        titulo='Processo homologado aguardando validação',
        mensagem=(
            f'O supervisor {revisor.nome} homologou o processo "{processo.nome}" '
            f'({processo.setor}). Ele aguarda sua validação.'
        ),
        processo=processo,
    )


def _solicitar_correcao(*, processo: Processo, revisor: User, parecer: str) -> None:
    processo.status = StatusProcesso.AJUSTES_SOLICITADOS
    processo.aprovado_por = None
    processo.aprovado_em = None
    processo.save()

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.CORRECAO,
        descricao=f'Correção solicitada por {revisor.nome}.',
        autor=revisor,
        metadados={'parecer': parecer},
    )
    _notificar_responsavel(
        processo=processo,
        titulo='Correção solicitada no seu processo',
        mensagem=(
            f'O supervisor {revisor.nome} solicitou correções no processo '
            f'"{processo.nome}". Justificativa: {parecer}'
        ),
    )


def _notificar_responsavel(*, processo: Processo, titulo: str, mensagem: str) -> None:
    responsavel = _responsavel_do_processo(processo)
    if responsavel is None:
        return
    notificacao_service.notificar(
        destinatario=responsavel,
        titulo=titulo,
        mensagem=mensagem,
        processo=processo,
    )


def _registrar_alteracao(*, processo: Processo, usuario: User, campos: dict) -> None:
    """Registra no histórico apenas edições de conteúdo do mapeamento."""
    relevantes = {
        campo: valor
        for campo, valor in campos.items()
        if campo in {'nome', 'objetivo', 'descricao', 'legislacao', 'setor', 'status', 'etapa_atual'}
    }
    if not relevantes:
        return

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.ALTERACAO,
        descricao=f'Alteração realizada por {usuario.nome}.',
        autor=usuario,
        metadados={'campos': list(relevantes.keys())},
    )


def _require_coordenador_ou_admin(*, processo: Processo, usuario: User, acao: str) -> None:
    if usuario.papel not in (PapelUsuario.COORDENADOR, PapelUsuario.ADMIN):
        raise PermissionDenied(f'Apenas coordenadores ou administradores podem {acao}.')
    _require_escopo_setor(
        usuario=usuario,
        processo=processo,
        mensagem=f'Você só pode {acao} de processos dos setores que coordena.',
    )
    if processo.status != StatusProcesso.APROVADO:
        raise ValidationError(
            {'status': 'Somente processos homologados pela supervisão aguardam o aval do coordenador.'}
        )


@transaction.atomic
def publicar_processo(*, processo: Processo, usuario: User, parecer: str = '') -> Processo:
    """Aval final do coordenador: publica um processo já homologado pelo supervisor."""
    _require_coordenador_ou_admin(processo=processo, usuario=usuario, acao='dar o aval final')

    RevisaoGovernanca.objects.create(
        processo=processo,
        versao_bpmn=processo.versoes_bpmn.order_by('-criado_em').first(),
        revisor=usuario,
        etapa=EtapaGovernanca.COORDENACAO,
        decisao=DecisaoGovernanca.APROVADO,
        parecer=parecer.strip() or 'Aval final concedido; processo publicado.',
    )

    processo.status = StatusProcesso.PUBLICADO
    processo.publicado_por = usuario
    processo.publicado_em = timezone.now()
    processo.save(update_fields=['status', 'publicado_por', 'publicado_em', 'atualizado_em'])

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.VALIDACAO,
        descricao=f'Processo validado pelo coordenador {usuario.nome}.',
        autor=usuario,
        metadados={'parecer': parecer},
    )
    notificacao_service.notificar_varios(
        destinatarios=_interessados_no_processo(processo),
        titulo='Processo validado',
        mensagem=f'O coordenador {usuario.nome} validou o processo "{processo.nome}".',
        processo=processo,
    )
    return processo


@transaction.atomic
def devolver_para_supervisao(*, processo: Processo, usuario: User, parecer: str) -> Processo:
    """Coordenador recusa o aval final e devolve o processo para nova análise do supervisor."""
    _require_coordenador_ou_admin(processo=processo, usuario=usuario, acao='devolver à supervisão')

    parecer = (parecer or '').strip()
    if len(parecer) < PARECER_MINIMO_DEVOLUCAO:
        raise ValidationError(
            {'parecer': f'Explique a devolução com pelo menos {PARECER_MINIMO_DEVOLUCAO} caracteres.'}
        )

    RevisaoGovernanca.objects.create(
        processo=processo,
        versao_bpmn=processo.versoes_bpmn.order_by('-criado_em').first(),
        revisor=usuario,
        etapa=EtapaGovernanca.COORDENACAO,
        decisao=DecisaoGovernanca.AJUSTES_SOLICITADOS,
        parecer=parecer,
    )

    processo.status = StatusProcesso.AGUARDANDO_VALIDACAO
    processo.aprovado_por = None
    processo.aprovado_em = None
    processo.save(update_fields=['status', 'aprovado_por', 'aprovado_em', 'atualizado_em'])

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.CORRECAO,
        descricao=f'Ajustes solicitados pelo coordenador {usuario.nome}; processo devolvido à supervisão.',
        autor=usuario,
        metadados={'parecer': parecer, 'etapa': EtapaGovernanca.COORDENACAO},
    )
    notificacao_service.notificar_varios(
        destinatarios=[
            *_usuarios_do_setor(processo=processo, papel=PapelUsuario.SUPERVISOR),
            *([_responsavel_do_processo(processo)] if _responsavel_do_processo(processo) else []),
        ],
        titulo='Ajustes solicitados pelo coordenador',
        mensagem=(
            f'O coordenador {usuario.nome} solicitou ajustes no processo "{processo.nome}". '
            f'Justificativa: {parecer}'
        ),
        processo=processo,
    )
    return processo


def _interessados_no_processo(processo: Processo) -> list[User]:
    """Supervisor que homologou e responsável pelo mapeamento."""
    interessados = [processo.aprovado_por, _responsavel_do_processo(processo), processo.criado_por]
    return [usuario for usuario in interessados if usuario is not None]


@transaction.atomic
def excluir_processo(
    *,
    processo: Processo,
    usuario: User,
    motivo: str = '',
) -> ExclusaoProcesso:
    """Exclui logicamente um processo em construção e registra evento de auditoria."""
    _require_process_owner_or_admin(processo=processo, usuario=usuario)
    if processo.status not in STATUS_EXCLUSAO_PERMITIDOS:
        raise ValidationError({'status': 'Processos enviados ou aprovados não podem ser excluídos.'})

    exclusao = ExclusaoProcesso.objects.create(
        processo=processo,
        usuario=usuario,
        usuario_nome=usuario.nome,
        usuario_email=usuario.email,
        numero_versao=processo.versao_atual,
        motivo=motivo.strip(),
    )
    processo.status = StatusProcesso.EXCLUIDO
    processo.save(update_fields=['status', 'atualizado_em'])

    historico_service.registrar(
        processo=processo,
        tipo=TipoEventoProcesso.EXCLUSAO,
        descricao=f'Processo excluído por {usuario.nome}.',
        autor=usuario,
        metadados={'motivo': motivo.strip()},
    )
    return exclusao
