"""
Identificação do processo oficial correspondente à pergunta do colaborador.

Estratégia da Fase 1 (sem embeddings):

1. Expansão dos termos consultados pelos sinônimos cadastrados.
2. **Recuperação** (recall): no PostgreSQL usa-se a busca textual nativa
   (``django.contrib.postgres``, config ``portuguese``) sobre a coluna
   ``texto_busca`` — sem acentos, para que documento e consulta passem pelo
   mesmo stemmer. Nos demais bancos (SQLite em desenvolvimento/testes) a
   recuperação percorre o índice em memória.
3. **Pontuação** (precision): a mesma função determinística nos dois bancos,
   comparando os termos da consulta com os termos do processo e com os termos do
   nome. É isso que define o limiar de confiança, mantendo o comportamento
   previsível e testável.
4. Reordenação opcional dos top candidatos pelo LLM já existente no projeto —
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
#: Quantos documentos a recuperação pode devolver antes da pontuação.
FATOR_RECALL = 5
MINIMO_RECALL = 20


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


def _recuperar_postgres(tokens: list[str], limite: int) -> tuple[list[str], dict[str, float]]:
    """
    Recupera candidatos com o FTS do PostgreSQL e devolve ``(ids, rank_normalizado)``.

    Usa OR entre os termos (``raw``) em vez de AND: perguntas reais são longas e
    exigir todos os termos zeraria a recuperação. O ranking do PostgreSQL decide
    quem entra; a pontuação final é feita fora, de forma determinística.
    """
    from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

    expressao = ' | '.join(token for token in tokens if token)
    if not expressao.strip():
        return [], {}

    # A coluna é gravada sem acentos; o filtro precisa usar o operador de match
    # (``@@``) gerado por ``filter(busca=consulta)``, porque ``ts_rank`` devolve
    # valores residuais (ex.: 1e-20) mesmo sem casar.
    vetor = SearchVector('texto_busca', config='portuguese', weight='A')
    consulta = SearchQuery(expressao, config='portuguese', search_type='raw')

    registros = list(
        IndiceOrientacao.objects.annotate(busca=vetor, rank=SearchRank(vetor, consulta))
        .filter(busca=consulta)
        .order_by('-rank')
        .values_list('id', 'rank')[:limite]
    )
    if not registros:
        return [], {}

    maior = max(float(rank or 0.0) for _, rank in registros) or 1.0
    ids = [str(identificador) for identificador, _ in registros]
    ranks = {
        str(identificador): min(float(rank or 0.0) / maior, 1.0)
        for identificador, rank in registros
    }
    return ids, ranks


def _pontuar(indice: IndiceOrientacao, consultados: list[str], *, base: int) -> float:
    """
    Aderência lexical entre os termos da consulta e os do processo (0..1).

    ``consultados`` inclui as variações de sinônimos; ``base`` é a quantidade de
    termos da pergunta original. Usar a base no denominador evita que a expansão
    de sinônimos dilua a pontuação de uma correspondência legítima.
    """
    termos_indice = set(indice.termos or [])
    termos_nome = set(tokenizar(indice.processo.nome or ''))

    bruto = 0.0
    for token in consultados:
        if token in termos_nome:
            bruto += PESO_NOME
        elif token in termos_indice:
            bruto += PESO_TEXTO

    if bruto <= 0:
        return 0.0

    score = min(bruto / (PESO_NOME * max(base, 1)), 1.0)

    expressao = normalizar(' '.join(consultados))
    if expressao and expressao in normalizar(indice.texto_busca or indice.texto_indexado):
        score = min(score + BONUS_EXPRESSAO, 1.0)

    return score


def buscar(texto: str, *, limite: int | None = None) -> list[Candidato]:
    """Retorna os candidatos ordenados por aderência (score normalizado 0..1)."""
    limite = limite or int(getattr(settings, 'ORIENTACOES_MAX_CANDIDATOS', 5))

    mapa = sinonimos_service.mapa_de_sinonimos()
    tokens = sinonimos_service.expandir_expressao(texto, mapa=mapa)
    if not tokens:
        return []

    consultados = list(dict.fromkeys(tokens))
    base = max(len(tokenizar(texto)), 1)

    if _banco_e_postgres():
        ids, _ranks = _recuperar_postgres(consultados, max(limite * FATOR_RECALL, MINIMO_RECALL))
        if not ids:
            return []
        indices = {
            str(indice.id): indice
            for indice in IndiceOrientacao.objects.select_related('processo', 'versao').filter(id__in=ids)
        }
    else:
        indices = {
            str(indice.id): indice
            for indice in IndiceOrientacao.objects.select_related('processo', 'versao')
        }

    candidatos = [
        Candidato(indice=indice, score=score)
        for indice in indices.values()
        if (score := _pontuar(indice, consultados, base=base)) > 0
    ]

    candidatos.sort(key=lambda candidato: candidato.score, reverse=True)
    return candidatos[:limite]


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
        'Você apoia um assistente de orientação processual. Receberá a pergunta de um '
        'colaborador e uma lista fechada de processos oficiais. Sua única tarefa é ordenar os '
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
