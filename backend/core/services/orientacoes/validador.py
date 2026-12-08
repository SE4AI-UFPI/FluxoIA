"""
Validador de lastro: garante que a resposta não afirme nada fora das evidências.

A checagem é conservadora e barata — procura prazos, números, setores e
documentos que não existem no pacote de evidências. Se encontrar, a resposta do
LLM é descartada e o texto determinístico (montado a partir da fonte oficial)
assume.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .normalizacao import tokenizar

_PRAZO = re.compile(
    r'\b\d+\s*(?:dias?|dias?\s+uteis|dias?\s+úteis|mes(?:es)?|mês|meses|horas?|semanas?)\b',
    re.IGNORECASE,
)
_NUMERO = re.compile(r'\b\d{2,}\b')
_MARCADOR_LISTA = re.compile(r'^\s*(?:\d+[.)]|[-*•])\s*', re.MULTILINE)

#: Sequência de palavras com inicial maiúscula — candidata a nome próprio
#: (setor ou documento). Só nomes próprios são checados, para não transformar
#: palavras comuns da resposta em falso positivo.
_SEQUENCIA_TITULO = (
    r'[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][\wÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç\'’-]+'
    r'(?:\s+(?:(?:de|da|do|dos|das|e)\s+)?'
    r'[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][\wÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç\'’-]+){0,5}'
)

# A palavra-chave é case-insensitive; o nome capturado continua exigindo inicial
# maiúscula, para não confundir palavras comuns com nome de setor/documento.
_PADRAO_SETOR = re.compile(
    r'(?i:\b(?:setor|secretaria|superintend[eê]ncia|coordena[cç][aã]o|diretoria|'
    r'divis[aã]o|unidade|ger[eê]ncia)\s+(?:de\s+|da\s+|do\s+|municipal\s+)?)'
    rf'(?P<nome>{_SEQUENCIA_TITULO})'
)

_PADRAO_DOCUMENTO = re.compile(
    r'(?i:\b(?:comprovante|certid[aã]o|declara[cç][aã]o|requerimento|alvar[aá]|laudo|'
    r'documento|formul[aá]rio|procura[cç][aã]o|contrato)\s+(?:de\s+|da\s+|do\s+)?)'
    rf'(?P<nome>{_SEQUENCIA_TITULO})'
)


def _corpus_autorizado(evidencias: dict[str, Any], fontes: list[dict[str, Any]]) -> str:
    return (
        json.dumps(evidencias, ensure_ascii=False)
        + json.dumps(fontes, ensure_ascii=False)
    ).lower()


def _vocabulario(evidencias: dict[str, Any], fontes: list[dict[str, Any]]) -> set[str]:
    return set(tokenizar(_corpus_autorizado(evidencias, fontes), remover_stopwords=False))


def _validar_entidades(
    texto: str,
    vocabulario: set[str],
) -> list[str]:
    """Sinaliza setores/documentos citados que não constam nas evidências."""
    problemas: list[str] = []

    for padrao, rotulo in ((_PADRAO_SETOR, 'setor'), (_PADRAO_DOCUMENTO, 'documento')):
        for match in padrao.finditer(texto):
            nome = (match.group('nome') or '').strip()
            tokens = tokenizar(nome)
            if not tokens:
                continue
            if any(token not in vocabulario for token in tokens):
                problemas.append(f'{rotulo}_sem_lastro:{nome}')
                return problemas

    return problemas


def validar(
    resposta: str,
    *,
    evidencias: dict[str, Any],
    fontes: list[dict[str, Any]] | None = None,
) -> tuple[bool, list[str]]:
    """
    Devolve ``(aprovada, problemas)``.

    Problemas possíveis: ``prazo_sem_lastro``, ``numero_sem_lastro``,
    ``setor_sem_lastro`` e ``documento_sem_lastro``.
    """
    problemas: list[str] = []
    if not resposta:
        return False, ['resposta_vazia']

    texto = _MARCADOR_LISTA.sub('', resposta)
    corpus = _corpus_autorizado(evidencias, fontes or [])

    if _PRAZO.search(texto) and not str(evidencias.get('prazo') or '').strip():
        problemas.append('prazo_sem_lastro')

    numeros_resposta = set(_NUMERO.findall(texto))
    if numeros_resposta:
        numeros_corpus = set(_NUMERO.findall(corpus))
        # Códigos de processo/versão podem aparecer sem estar em evidencias.
        for numero in numeros_resposta - numeros_corpus:
            if re.fullmatch(r'0*\d{1,5}', numero) and len(numero) <= 5:
                continue
            if numero in str(evidencias.get('prazo') or ''):
                continue
            problemas.append(f'numero_sem_lastro:{numero}')
            break

    if problemas:
        return False, problemas

    problemas.extend(_validar_entidades(texto, _vocabulario(evidencias, fontes or [])))

    return not problemas, problemas
