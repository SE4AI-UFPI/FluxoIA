"""Orquestração do assistente de Orientações."""

from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ...models import (
    IndiceOrientacao,
    OrientacaoConsulta,
    OrientacaoFeedback,
    OrientacaoMensagem,
    PapelMensagemOrientacao,
    StatusConsultaOrientacao,
)
from . import esclarecimento, identificador, mascaramento, navegador_fluxo, redator, registro_nao_encontrado, validador

logger = logging.getLogger(__name__)

TEXTO_NAO_ENCONTRADA = (
    'Não encontrei um processo oficial validado que corresponda a essa situação.\n\n'
    'O que você pode fazer:\n'
    '1. Tentar descrever o serviço com outras palavras (ex.: o que você precisa obter ou resolver).\n'
    '2. Procurar o protocolo geral ou a ouvidoria do órgão responsável.\n'
    '3. Se você já sabe qual secretaria atende o caso, informe o nome dela na próxima mensagem.\n\n'
    'Sua consulta foi registrada sem dados pessoais, para que a área responsável avalie a '
    'publicação de um processo para esse tipo de demanda.'
)

TEXTO_LIMITE_MENSAGENS = (
    'Esta conversa atingiu o limite de mensagens. Para tratar de outro assunto, abra uma nova '
    'consulta na página de Orientações.'
)

TEXTO_NENHUM_CANDIDATO = (
    'Entendido — nenhum dos processos sugeridos é o que você precisa.\n\n'
    'Registrei a lacuna para a equipe responsável avaliar a publicação desse processo '
    'no FluxoIA. Enquanto isso, o caminho mais rápido é procurar o protocolo geral ou a '
    'ouvidoria do órgão, que conseguem encaminhar o pedido mesmo sem o fluxo publicado.'
)


def habilitado() -> bool:
    return bool(getattr(settings, 'ORIENTACOES_ENABLED', False))


def _limiar_confianca() -> float:
    return float(getattr(settings, 'ORIENTACOES_LIMIAR_CONFIANCA', 0.35))


def _limiar_confirmacao() -> float:
    """Piso abaixo do qual nem vale a pena apresentar candidatos ao colaborador."""
    return float(getattr(settings, 'ORIENTACOES_LIMIAR_CONFIRMACAO', 0.15))


def _max_mensagens() -> int:
    return int(getattr(settings, 'ORIENTACOES_MAX_MENSAGENS_POR_CONSULTA', 8))


def _max_esclarecimentos() -> int:
    return int(getattr(settings, 'ORIENTACOES_MAX_CLARIFICACOES', 2))


def _mensagens_restantes(consulta: OrientacaoConsulta) -> int:
    return max(_max_mensagens() - consulta.mensagens.count(), 0)


def _payload(
    consulta: OrientacaoConsulta,
    *,
    resposta: str = '',
    fontes: list[dict[str, Any]] | None = None,
    evidencias: dict[str, Any] | None = None,
    opcoes: list[dict[str, Any]] | None = None,
    aviso: str = '',
    em_revisao: bool = False,
) -> dict[str, Any]:
    processo = consulta.processo
    return {
        'consulta_id': str(consulta.id),
        'status': consulta.status,
        'confianca': round(float(consulta.confianca or 0.0), 3),
        'resposta': resposta,
        'fontes': fontes or [],
        'evidencias': evidencias or {},
        'opcoes': opcoes or [],
        'em_revisao': bool(em_revisao),
        'processo': (
            {
                'processo_id': str(processo.id),
                'nome': processo.nome,
                'codigo': processo.codigo or '',
                'setor': processo.setor,
                'versao': consulta.versao_numero,
            }
            if processo
            else None
        ),
        'aviso': aviso,
        'mensagens_restantes': _mensagens_restantes(consulta),
        'consultado_em': timezone.now().isoformat(),
    }


def _registrar_mensagem(
    consulta: OrientacaoConsulta,
    papel: str,
    conteudo: str,
    *,
    fontes: list[dict[str, Any]] | None = None,
    evidencias: dict[str, Any] | None = None,
    opcoes: list[dict[str, Any]] | None = None,
) -> OrientacaoMensagem:
    mensagem = OrientacaoMensagem.objects.create(
        consulta=consulta,
        papel=papel,
        conteudo=conteudo,
        fontes=fontes or [],
        evidencias=evidencias or {},
        opcoes=opcoes or [],
    )
    OrientacaoConsulta.objects.filter(pk=consulta.pk).update(
        total_mensagens=consulta.mensagens.count(),
        atualizado_em=timezone.now(),
    )
    consulta.refresh_from_db(fields=['total_mensagens', 'atualizado_em'])
    return mensagem


def _responder_com_indice(consulta: OrientacaoConsulta, indice: IndiceOrientacao, pergunta: str) -> dict[str, Any]:
    """Monta a resposta usando apenas o snapshot publicado do processo."""
    processo = indice.processo
    evidencias = navegador_fluxo.montar_evidencias(indice.estrutura, pergunta)
    fontes = redator.montar_fontes(processo, indice)

    texto = redator.redigir(processo=processo, evidencias=evidencias, fontes=fontes)
    aprovada, problemas = validador.validar(texto, evidencias=evidencias, fontes=fontes)
    if not aprovada:
        logger.info('Resposta descartada pelo validador (%s); usando template.', problemas)
        texto = redator.redigir_template(processo=processo, evidencias=evidencias, fontes=fontes)

    OrientacaoConsulta.objects.filter(pk=consulta.pk).update(
        status=StatusConsultaOrientacao.RESPONDIDA,
        processo=processo,
        versao_numero=indice.versao_numero,
        confianca=consulta.confianca,
    )
    consulta.refresh_from_db()

    evidencias_resposta = {
        'passos': evidencias.get('passos') or [],
        'etapa_atual': evidencias.get('etapa_atual') or '',
        'documentos': evidencias.get('documentos') or [],
        'prazo': evidencias.get('prazo') or '',
        'condicoes': evidencias.get('condicoes') or [],
    }

    _registrar_mensagem(
        consulta,
        PapelMensagemOrientacao.ASSISTENTE,
        texto,
        fontes=fontes,
        evidencias=evidencias_resposta,
    )

    return _payload(
        consulta,
        resposta=texto,
        fontes=fontes,
        em_revisao=indice.em_revisao,
        evidencias=evidencias_resposta,
    )


def _responder_nao_encontrada(
    consulta: OrientacaoConsulta,
    termo: str,
    *,
    prefixo: str = '',
) -> dict[str, Any]:
    texto = f'{prefixo}\n\n{TEXTO_NAO_ENCONTRADA}' if prefixo else TEXTO_NAO_ENCONTRADA

    OrientacaoConsulta.objects.filter(pk=consulta.pk).update(
        status=StatusConsultaOrientacao.NAO_ENCONTRADA,
        processo=None,
        versao_numero='',
    )
    consulta.refresh_from_db()

    registro_nao_encontrado.registrar(termo=termo, consulta=consulta)
    _registrar_mensagem(consulta, PapelMensagemOrientacao.ASSISTENTE, texto)
    return _payload(consulta, resposta=texto)


def _responder_esclarecimento(consulta: OrientacaoConsulta, candidatos) -> dict[str, Any]:
    opcoes = esclarecimento.montar_opcoes(candidatos)
    texto = esclarecimento.texto_pergunta(opcoes)

    OrientacaoConsulta.objects.filter(pk=consulta.pk).update(
        status=StatusConsultaOrientacao.ESCLARECIMENTO,
        processo=None,
        versao_numero='',
    )
    consulta.refresh_from_db()

    _registrar_mensagem(consulta, PapelMensagemOrientacao.ASSISTENTE, texto, opcoes=opcoes)
    return _payload(consulta, resposta=texto, opcoes=opcoes)


def _processar(consulta: OrientacaoConsulta, texto: str, *, escolhido: dict[str, Any] | None = None) -> dict[str, Any]:
    if escolhido and escolhido.get('acao') == esclarecimento.ACAO_NENHUM:
        return _responder_nao_encontrada(consulta, texto, prefixo=TEXTO_NENHUM_CANDIDATO)

    if escolhido and escolhido.get('processo_id'):
        indice = IndiceOrientacao.objects.select_related('processo', 'versao').filter(
            processo_id=escolhido['processo_id'],
        ).first()
        if indice is not None:
            consulta.confianca = float(escolhido.get('score') or 1.0)
            return _responder_com_indice(consulta, indice, texto)

    candidatos = identificador.buscar(texto)
    candidatos = identificador.reordenar_com_llm(texto, candidatos)

    if not candidatos:
        return _responder_nao_encontrada(consulta, texto)

    melhor = candidatos[0]
    consulta.confianca = melhor.score

    esclarecimentos_feitos = consulta.mensagens.filter(
        papel=PapelMensagemOrientacao.ASSISTENTE,
    ).exclude(opcoes=[]).count()

    if melhor.score < _limiar_confirmacao():
        if len(candidatos) >= 2 and esclarecimentos_feitos < _max_esclarecimentos():
            return _responder_esclarecimento(consulta, candidatos)
        return _responder_nao_encontrada(consulta, texto)

    if melhor.score < _limiar_confianca():
        if esclarecimentos_feitos < _max_esclarecimentos():
            # Evidência fraca: em vez de responder sobre o processo errado, mostra
            # as opções (com o escopo de cada uma) e deixa o colaborador decidir.
            return _responder_esclarecimento(consulta, candidatos)
        return _responder_nao_encontrada(consulta, texto)

    return _responder_com_indice(consulta, melhor.indice, texto)


@transaction.atomic
def consultar(*, sessao_id: str, texto: str, ip: str | None = None) -> dict[str, Any]:
    """Cria uma consulta nova e devolve a primeira resposta."""
    texto_mascarado = mascaramento.mascarar(texto)

    consulta = OrientacaoConsulta.objects.create(
        sessao_id=(sessao_id or 'anonimo')[:64],
        ip_hash=mascaramento.hash_ip(ip),
        texto_consulta=texto_mascarado,
    )
    _registrar_mensagem(consulta, PapelMensagemOrientacao.USUARIO, texto_mascarado)

    try:
        return _processar(consulta, texto_mascarado)
    except Exception as erro:  # noqa: BLE001 - nunca expor stack ao colaborador
        logger.exception('Falha ao processar consulta de orientação: %s', erro)
        OrientacaoConsulta.objects.filter(pk=consulta.pk).update(status=StatusConsultaOrientacao.ERRO)
        consulta.refresh_from_db()
        texto_erro = (
            'Não foi possível concluir a consulta agora. Tente novamente em alguns instantes; '
            'se o problema persistir, procure o protocolo geral do órgão responsável.'
        )
        _registrar_mensagem(consulta, PapelMensagemOrientacao.ASSISTENTE, texto_erro)
        return _payload(consulta, resposta=texto_erro)


@transaction.atomic
def continuar(*, consulta: OrientacaoConsulta, texto: str) -> dict[str, Any]:
    """Continua a conversa (esclarecimento ou nova pergunta sobre o mesmo processo)."""
    if consulta.mensagens.count() >= _max_mensagens():
        return _payload(consulta, aviso=TEXTO_LIMITE_MENSAGENS)

    texto_mascarado = mascaramento.mascarar(texto)
    _registrar_mensagem(consulta, PapelMensagemOrientacao.USUARIO, texto_mascarado)

    escolhido: dict[str, Any] | None = None
    if consulta.status == StatusConsultaOrientacao.ESCLARECIMENTO:
        ultima = (
            consulta.mensagens.filter(papel=PapelMensagemOrientacao.ASSISTENTE)
            .exclude(opcoes=[])
            .order_by('-criado_em')
            .first()
        )
        if ultima is not None:
            escolhido = esclarecimento.resolver_escolha(texto_mascarado, ultima.opcoes or [])

    try:
        return _processar(consulta, texto_mascarado, escolhido=escolhido)
    except Exception as erro:  # noqa: BLE001
        logger.exception('Falha ao continuar consulta de orientação: %s', erro)
        texto_erro = (
            'Não foi possível continuar esta consulta agora. Tente novamente em alguns instantes.'
        )
        _registrar_mensagem(consulta, PapelMensagemOrientacao.ASSISTENTE, texto_erro)
        return _payload(consulta, resposta=texto_erro)


def registrar_feedback(*, consulta: OrientacaoConsulta, util: bool, motivo: str = '') -> OrientacaoFeedback:
    """Avaliação de utilidade (uma por consulta; reenvio atualiza)."""
    feedback, _ = OrientacaoFeedback.objects.update_or_create(
        consulta=consulta,
        defaults={'util': bool(util), 'motivo': mascaramento.mascarar((motivo or '')[:255])},
    )
    return feedback


def obter_consulta(consulta_id) -> OrientacaoConsulta | None:
    return (
        OrientacaoConsulta.objects.select_related('processo')
        .filter(pk=consulta_id)
        .first()
    )


def status_do_servico() -> dict[str, Any]:
    """Informação pública mínima para o frontend decidir exibir o acesso."""
    return {
        'habilitado': habilitado(),
        'retencao_dias': int(getattr(settings, 'ORIENTACOES_RETENCAO_DIAS', 365)),
        'max_mensagens': _max_mensagens(),
    }
