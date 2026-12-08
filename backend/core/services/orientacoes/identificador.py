"""
Identificação do processo oficial correspondente à pergunta do cidadão.

Estratégia da Fase 1 (sem embeddings):

1. Expansão dos termos consultados pelos sinônimos cadastrados.
2. Busca textual no PostgreSQL (``django.contrib.postgres``, config
   ``portuguese``) quando o banco é PostgreSQL; nos demais bancos (SQLite em
   desenvolvimento/testes) aplica-se uma pontuação determinística por termos.
3. Reordenação opcional dos top candidatos pelo LLM já existente no projeto —
   nunca para descobrir candidatos novos, apenas para desempatar.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from django.conf import settings
from django.db import connection

from ...models import IndiceOrientacao
from . import sinonimos as sinonimos_service
from .normalizacao import normalizar, tokenizar

logger = logging.getLogger(__name__)

PESO_NOME = 3.0
PESO_TEXTO = 1.0
BONUS_EXPRESSAO = 0.2


@dataclass
class Candidato:
    """Processo candidato com a pontuação de aderência à pergunta."""

    indice: IndiceOrientacao
    score: float

    @property
    def processo(self):
        return self.indice.processo


def _banco_e_postgres() -> bool:
    return connection.vendor == 'postgresql'


def _buscar_postgres(tokens: list[str], limite: int) -> list[tuple[str, float]]:
    """Busca textual nativa do PostgreSQL com ranking por relevância."""
    from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

    expressao = ' '.join(tokens)
    if not expressao.strip():
        return []

    vetor = SearchVector('texto_indexado', config='portuguese', weight='A')
    consulta = SearchQuery(expressao, config='portuguese', search_type='websearch')

    registros = (
        IndiceOrientacao.objects.annotate(rank=SearchRank(vetor, consulta))
        .filter(rank__gt=0)
        .order_by('-rank')
        .values_list('id', 'rank')[:limite]
    )
    resultados = [(str(identificador), float(rank or 0)) for identificador, rank in registros]
    if not resultados:
        return []

    maior = max(rank for _, rank in resultados) or 1.0
    return [(identificador, min(rank / maior, 1.0)) for identificador, rank in resultados]


def _buscar_por_termos(tokens: list[str], limite: int) -> list[tuple[str, float]]:
    """Pontuação determinística por sobreposição de termos (SQLite e afins)."""
    if not tokens:
        return []

    consultados = list(dict.fromkeys(tokens))
    pontuacoes: list[tuple[str, float]] = []

    for indice in IndiceOrientacao.objects.select_related('processo').all():
        termos_indice = set(indice.termos or [])
        termos_nome = set(tokenizar(indice.processo.nome or ''))

        bruto = 0.0
        for token in consultados:
            if token in termos_nome:
                bruto += PESO_NOME
            elif token in termos_indice:
                bruto += PESO_TEXTO

        if bruto <= 0:
            continue

        score = bruto / (PESO_NOME * len(consultados))
        score = min(score, 1.0)

        # Bônus quando a expressão completa aparece no texto indexado.
        expressao = normalizar(' '.join(consultados))
        if expressao and expressao in normalizar(indice.texto_indexado):
            score = min(score + BONUS_EXPRESSAO, 1.0)

        pontuacoes.append((str(indice.id), score))

    pontuacoes.sort(key=lambda item: item[1], reverse=True)
    return pontuacoes[:limite]


def buscar(texto: str, *, limite: int | None = None) -> list[Candidato]:
    """Retorna os candidatos ordenados por aderência (score normalizado 0..1)."""
    limite = limite or int(getattr(settings, 'ORIENTACOES_MAX_CANDIDATOS', 5))

    mapa = sinonimos_service.mapa_de_sinonimos()
    tokens = sinonimos_service.expandir_expressao(texto, mapa=mapa)
    if not tokens:
        return []

    if _banco_e_postgres():
        bruto = _buscar_postgres(tokens, limite)
    else:
        bruto = _buscar_por_termos(tokens, limite)

    if not bruto:
        return []

    # ``in_bulk`` devolve as chaves como UUID; normalizamos para comparar com os
    # identificadores textuais usados na pontuação.
    indices = {
        str(chave): valor
        for chave, valor in IndiceOrientacao.objects.select_related('processo', 'versao')
        .in_bulk([identificador for identificador, _ in bruto])
        .items()
    }
    candidatos = [
        Candidato(indice=indices[identificador], score=score)
        for identificador, score in bruto
        if identificador in indices
    ]
    candidatos.sort(key=lambda candidato: candidato.score, reverse=True)
    return candidatos


def reordenar_com_llm(texto: str, candidatos: list[Candidato]) -> list[Candidato]:
    """
    Pede ao LLM para escolher/ordenar entre candidatos **já encontrados**.

    Qualquer falha do provedor mantém a ordem heurística: o assistente nunca
    deixa de responder por indisponibilidade de IA.
    """
    if not candidatos or len(candidatos) < 2:
        return candidatos
    if not getattr(settings, 'ORIENTACOES_USAR_LLM', True):
        return candidatos

    from ..llm_client import LLMClient

    linhas = '\n'.join(
        f'- id={candidato.indice.processo_id} | {candidato.processo.nome} | '
        f'setor: {candidato.processo.setor} | objetivo: {candidato.processo.objetivo[:160]}'
        for candidato in candidatos
    )
    system_prompt = (
        'Você apoia um assistente público de orientação processual. Receberá a pergunta de um '
        'cidadão e uma lista fechada de processos oficiais. Sua única tarefa é ordenar os '
        'processos por aderência à pergunta. Responda apenas com JSON válido no formato '
        '{"ordem": ["<id>", ...], "confianca": 0.0}. Nunca invente ids fora da lista.'
    )
    user_prompt = f'Pergunta: {texto}\n\nProcessos candidatos:\n{linhas}'

    try:
        dados, _ = LLMClient().gerar_json(system_prompt=system_prompt, user_prompt=user_prompt)
    except Exception as erro:  # noqa: BLE001 - degradação controlada
        logger.info('Reordenação por LLM indisponível: %s', erro)
        return candidatos

    ordem = dados.get('ordem') if isinstance(dados, dict) else None
    if not isinstance(ordem, list):
        return candidatos

    por_id = {str(candidato.indice.processo_id): candidato for candidato in candidatos}
    reordenados = [por_id[str(identificador)] for identificador in ordem if str(identificador) in por_id]
    if not reordenados:
        return candidatos

    restantes = [candidato for candidato in candidatos if candidato not in reordenados]
    resultado = reordenados + restantes

    try:
        confianca_llm = float(dados.get('confianca'))
    except (TypeError, ValueError):
        confianca_llm = None

    if confianca_llm is not None:
        resultado[0].score = max(resultado[0].score, min(max(confianca_llm, 0.0), 1.0))

    return resultado
