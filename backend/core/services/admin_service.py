"""Regras de negócio do painel administrativo (gestão de acessos e usuários)."""

from __future__ import annotations

import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from core.models import (
    CategoriaEvento,
    ConfiguracaoSistema,
    ConviteUsuario,
    EventoAuditoria,
    PapelUsuario,
    StatusConvite,
    TipoConvite,
    User,
)
from core.serializers import UserSerializer
from core.services import user_service

logger = logging.getLogger(__name__)

PERFIS_ACESSO: list[dict] = [
    {
        'valor': PapelUsuario.ADMIN,
        'rotulo': 'Administrador',
        'descricao': 'Gestão completa de usuários, acessos, perfis e configurações do sistema.',
        'permissoes': [
            'Gerenciar usuários e convites',
            'Consultar auditoria de acessos',
            'Configurar parâmetros do sistema',
            'Acessar todos os módulos institucionais',
            'Publicar processos com aval final',
        ],
    },
    {
        'valor': PapelUsuario.SUPERVISOR,
        'rotulo': 'Supervisor de Setor',
        'descricao': 'Homologa tecnicamente os mapeamentos dos setores sob sua supervisão.',
        'permissoes': [
            'Validar e homologar processos',
            'Emitir parecer técnico',
            'Consultar relatórios e indicadores',
            'Exportar artefatos e dados',
        ],
    },
    {
        'valor': PapelUsuario.COORDENADOR,
        'rotulo': 'Coordenador',
        'descricao': 'Coordena equipes e concede o aval final que publica os mapeamentos.',
        'permissoes': [
            'Dar aval final e publicar processos homologados',
            'Mapear processos com assistente de IA',
            'Distribuir tarefas e gerenciar equipes',
            'Consultar indicadores operacionais',
        ],
    },
    {
        'valor': PapelUsuario.OPERACIONAL,
        'rotulo': 'Usuário Operacional',
        'descricao': 'Executa e acompanha as atividades de mapeamento da sua unidade.',
        'permissoes': [
            'Responder entrevistas guiadas',
            'Mapear e consultar processos da unidade',
            'Acompanhar o andamento dos mapeamentos',
        ],
    },
]


def _client_ip(request) -> str | None:
    if request is None:
        return None
    encaminhado = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if encaminhado:
        return encaminhado.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or None


def registrar_evento(
    *,
    categoria: str,
    acao: str,
    descricao: str,
    ator: User | None = None,
    alvo_email: str = '',
    request=None,
    metadados: dict | None = None,
) -> EventoAuditoria | None:
    """Registra um evento de auditoria sem interromper o fluxo principal em caso de falha."""
    try:
        return EventoAuditoria.objects.create(
            categoria=categoria,
            acao=acao,
            descricao=descricao[:255],
            ator=ator if ator and ator.pk else None,
            ator_email=getattr(ator, 'email', '') or '',
            alvo_email=alvo_email or '',
            ip=_client_ip(request),
            metadados=metadados or {},
        )
    except Exception:  # noqa: BLE001 - auditoria nunca deve derrubar a operação
        logger.exception('Falha ao registrar evento de auditoria: %s', acao)
        return None


def resumo_administrativo() -> dict:
    """Indicadores do topo do painel administrativo."""
    agregado = User.objects.aggregate(
        total=Count('id'),
        ativos=Count('id', filter=Q(is_active=True)),
        inativos=Count('id', filter=Q(is_active=False)),
    )
    convites_pendentes = ConviteUsuario.objects.filter(
        status=StatusConvite.PENDENTE,
        expira_em__gt=timezone.now(),
    ).count()
    perfis = User.objects.values('papel').distinct().count()

    return {
        'total_usuarios': agregado['total'] or 0,
        'usuarios_ativos': agregado['ativos'] or 0,
        'usuarios_inativos': agregado['inativos'] or 0,
        'convites_pendentes': convites_pendentes,
        'perfis_acesso': perfis or len(PERFIS_ACESSO),
    }


def perfis_acesso() -> list[dict]:
    """Catálogo de perfis com a quantidade de usuários em cada um."""
    contagem = dict(
        User.objects.values_list('papel').annotate(total=Count('id')).values_list('papel', 'total')
    )
    return [
        {**perfil, 'total_usuarios': contagem.get(perfil['valor'], 0)}
        for perfil in PERFIS_ACESSO
    ]


def setores_agregados() -> list[dict]:
    """Lista órgãos/unidades com a quantidade de usuários vinculados."""
    linhas = (
        User.objects.exclude(secretaria='')
        .values('secretaria', 'setor')
        .annotate(
            total_usuarios=Count('id'),
            ativos=Count('id', filter=Q(is_active=True)),
        )
        .order_by('secretaria', 'setor')
    )
    return [
        {
            'secretaria': linha['secretaria'],
            'setor': linha['setor'],
            'total_usuarios': linha['total_usuarios'],
            'usuarios_ativos': linha['ativos'],
        }
        for linha in linhas
    ]


def listar_eventos(
    *,
    categoria: str | None = None,
    termo: str | None = None,
    limite: int = 200,
) -> list[EventoAuditoria]:
    qs = EventoAuditoria.objects.select_related('ator')
    if categoria:
        qs = qs.filter(categoria=categoria)
    if termo:
        termo = termo.strip()
        qs = qs.filter(
            Q(descricao__icontains=termo)
            | Q(ator_email__icontains=termo)
            | Q(alvo_email__icontains=termo)
            | Q(acao__icontains=termo)
        )
    return list(qs[:limite])


def _validar_dominio_institucional(email: str) -> None:
    configuracao = ConfiguracaoSistema.carregar()
    if not configuracao.exigir_email_institucional:
        return
    dominio = (configuracao.dominio_institucional or '').strip().lower().lstrip('@')
    if dominio and not email.lower().endswith(f'@{dominio}'):
        raise ValidationError(
            {'email': f'O e-mail deve pertencer ao domínio institucional @{dominio}.'}
        )


def _link_ativacao(token: str) -> str:
    base = getattr(settings, 'FRONTEND_BASE_URL', 'http://localhost:5173').rstrip('/')
    return f'{base}/ativar-conta?token={token}'


def enviar_email_convite(convite: ConviteUsuario) -> bool:
    """Envia o e-mail com o link de convite/ativação. Retorna se o envio foi bem-sucedido."""
    configuracao = ConfiguracaoSistema.carregar()
    if not configuracao.notificacoes_email:
        return False

    link = _link_ativacao(convite.token)
    prazo = timezone.localtime(convite.expira_em).strftime('%d/%m/%Y %H:%M')
    assunto = (
        'Ative sua conta no FluxoIA'
        if convite.tipo == TipoConvite.ATIVACAO
        else 'Convite para cadastro no FluxoIA'
    )
    corpo = (
        f'Olá, {convite.nome}.\n\n'
        f'{configuracao.nome_instituicao} criou um acesso para você na plataforma FluxoIA.\n'
        f'Perfil de acesso: {convite.get_papel_display()}\n'
        f'Unidade: {convite.setor or "não informada"}\n\n'
        f'Conclua seu cadastro pelo link abaixo:\n{link}\n\n'
        f'Este link é pessoal e expira em {prazo}.\n\n'
        'Se você não reconhece este convite, ignore esta mensagem.'
    )

    try:
        send_mail(
            subject=assunto,
            message=corpo,
            from_email=configuracao.email_remetente or settings.DEFAULT_FROM_EMAIL,
            recipient_list=[convite.email],
            fail_silently=False,
        )
        return True
    except Exception:  # noqa: BLE001 - falha de e-mail não deve quebrar o cadastro
        logger.exception('Falha ao enviar e-mail de convite para %s', convite.email)
        return False


@transaction.atomic
def criar_convite(*, dados: dict, criado_por: User | None, request=None, notificar: bool = True):
    """Cria um convite de pré-cadastro (Fluxo B) com token seguro e expiração."""
    configuracao = ConfiguracaoSistema.carregar()
    email = dados['email'].strip().lower()
    _validar_dominio_institucional(email)

    convite = ConviteUsuario.objects.create(
        tipo=TipoConvite.CONVITE,
        nome=dados['nome'].strip(),
        email=email,
        secretaria=(dados.get('secretaria') or '').strip(),
        setor=(dados.get('setor') or '').strip(),
        cargo=(dados.get('cargo') or '').strip(),
        papel=dados.get('papel') or PapelUsuario.OPERACIONAL,
        token=secrets.token_urlsafe(32),
        expira_em=timezone.now() + timedelta(days=configuracao.dias_expiracao_convite),
        criado_por=criado_por if criado_por and criado_por.pk else None,
    )

    if notificar:
        enviar_email_convite(convite)

    registrar_evento(
        categoria=CategoriaEvento.CONVITES,
        acao='convite_criado',
        descricao=f'Convite enviado para {convite.nome} ({convite.email}).',
        ator=criado_por,
        alvo_email=convite.email,
        request=request,
        metadados={'papel': convite.papel, 'setor': convite.setor},
    )
    return convite


@transaction.atomic
def criar_convite_ativacao(*, usuario: User, criado_por: User | None, request=None) -> ConviteUsuario:
    """Cria (ou renova) o token de ativação de uma conta criada diretamente (Fluxo A)."""
    configuracao = ConfiguracaoSistema.carregar()
    ConviteUsuario.objects.filter(
        usuario=usuario,
        tipo=TipoConvite.ATIVACAO,
        status=StatusConvite.PENDENTE,
    ).update(status=StatusConvite.CANCELADO)

    convite = ConviteUsuario.objects.create(
        tipo=TipoConvite.ATIVACAO,
        nome=usuario.nome,
        email=usuario.email,
        secretaria=usuario.secretaria,
        setor=usuario.setor,
        cargo=usuario.cargo,
        papel=usuario.papel,
        token=secrets.token_urlsafe(32),
        expira_em=timezone.now() + timedelta(days=configuracao.dias_expiracao_convite),
        criado_por=criado_por if criado_por and criado_por.pk else None,
        usuario=usuario,
    )
    enviar_email_convite(convite)
    registrar_evento(
        categoria=CategoriaEvento.USUARIOS,
        acao='ativacao_enviada',
        descricao=f'E-mail de ativação enviado para {usuario.nome} ({usuario.email}).',
        ator=criado_por,
        alvo_email=usuario.email,
        request=request,
    )
    return convite


@transaction.atomic
def reenviar_convite(convite: ConviteUsuario, *, ator: User | None, request=None) -> ConviteUsuario:
    if convite.status == StatusConvite.ACEITO:
        raise ValidationError({'detail': 'Este convite já foi aceito e não pode ser reenviado.'})
    if convite.status == StatusConvite.CANCELADO:
        raise ValidationError({'detail': 'Este convite foi cancelado e não pode ser reenviado.'})

    configuracao = ConfiguracaoSistema.carregar()
    convite.token = secrets.token_urlsafe(32)
    convite.status = StatusConvite.PENDENTE
    convite.expira_em = timezone.now() + timedelta(days=configuracao.dias_expiracao_convite)
    convite.reenviado_em = timezone.now()
    convite.save(update_fields=['token', 'status', 'expira_em', 'reenviado_em'])
    enviar_email_convite(convite)

    registrar_evento(
        categoria=CategoriaEvento.CONVITES,
        acao='convite_reenviado',
        descricao=f'Convite reenviado para {convite.nome} ({convite.email}).',
        ator=ator,
        alvo_email=convite.email,
        request=request,
    )
    return convite


@transaction.atomic
def cancelar_convite(convite: ConviteUsuario, *, ator: User | None, request=None) -> ConviteUsuario:
    if convite.status == StatusConvite.ACEITO:
        raise ValidationError({'detail': 'Este convite já foi aceito e não pode ser cancelado.'})

    convite.status = StatusConvite.CANCELADO
    convite.save(update_fields=['status'])
    registrar_evento(
        categoria=CategoriaEvento.CONVITES,
        acao='convite_cancelado',
        descricao=f'Convite cancelado para {convite.nome} ({convite.email}).',
        ator=ator,
        alvo_email=convite.email,
        request=request,
    )
    return convite


def obter_convite_por_token(token: str) -> ConviteUsuario:
    try:
        convite = ConviteUsuario.objects.get(token=token)
    except ConviteUsuario.DoesNotExist as exc:
        raise ValidationError({'token': 'Convite inválido ou inexistente.'}) from exc

    if convite.status == StatusConvite.CANCELADO:
        raise ValidationError({'token': 'Este convite foi cancelado pelo administrador.'})
    if convite.status == StatusConvite.ACEITO:
        raise ValidationError({'token': 'Este convite já foi utilizado.'})
    if convite.expirado:
        raise ValidationError({'token': 'Este convite expirou. Solicite um novo convite.'})
    return convite


@transaction.atomic
def aceitar_convite(*, token: str, dados: dict, request=None) -> User:
    """Conclui o cadastro (Fluxo B) ou a ativação de conta (Fluxo A)."""
    convite = obter_convite_por_token(token)
    password = dados.pop('password')

    if convite.tipo == TipoConvite.ATIVACAO and convite.usuario_id:
        usuario = convite.usuario
        for campo in ('cpf', 'matricula', 'telefone', 'cargo', 'setor', 'secretaria'):
            valor = dados.get(campo)
            if valor:
                if campo == 'cpf':
                    valor = ''.join(caractere for caractere in valor if caractere.isdigit())
                setattr(usuario, campo, valor)
        usuario.set_password(password)
        usuario.is_active = True
        usuario.save()
    else:
        payload = {
            'nome': convite.nome,
            'email': convite.email,
            'papel': convite.papel,
            'secretaria': dados.get('secretaria') or convite.secretaria,
            'setor': dados.get('setor') or convite.setor,
            'cargo': dados.get('cargo') or convite.cargo,
            'telefone': dados.get('telefone') or '',
            'matricula': dados.get('matricula') or None,
            'cpf': dados.get('cpf') or '',
            'is_active': True,
            'password': password,
        }
        serializer = UserSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        usuario = user_service.criar_usuario(dados=serializer.validated_data)

    convite.status = StatusConvite.ACEITO
    convite.aceito_em = timezone.now()
    convite.usuario = usuario
    convite.save(update_fields=['status', 'aceito_em', 'usuario'])

    registrar_evento(
        categoria=CategoriaEvento.CONVITES,
        acao='convite_aceito',
        descricao=f'Cadastro concluído por {usuario.nome} ({usuario.email}).',
        ator=usuario,
        alvo_email=usuario.email,
        request=request,
        metadados={'tipo': convite.tipo, 'papel': usuario.papel},
    )
    return usuario


def atualizar_configuracao(*, dados: dict, usuario: User | None, request=None) -> ConfiguracaoSistema:
    configuracao = ConfiguracaoSistema.carregar()
    for campo, valor in dados.items():
        setattr(configuracao, campo, valor)
    configuracao.atualizado_por = usuario if usuario and usuario.pk else None
    configuracao.save()

    registrar_evento(
        categoria=CategoriaEvento.SISTEMA,
        acao='configuracao_atualizada',
        descricao='Configurações do sistema atualizadas.',
        ator=usuario,
        request=request,
        metadados={'campos': list(dados.keys())},
    )
    return configuracao
