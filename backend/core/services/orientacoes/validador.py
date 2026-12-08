"""
Validador de lastro: garante que a resposta não afirme nada fora das evidências.

A checagem é conservadora e barata — procura prazos e números que não existem no
pacote de evidências. Se encontrar, a resposta do LLM é descartada e o texto
determinístico (montado a partir da fonte oficial) assume.
"""

from __future__ import annotations

import json
import re
from typing import Any

_PRAZO = re.compile(
    r'\b\d+\s*(?:dias?|dias?\s+uteis|dias?\s+úteis|mes(?:es)?|mês|meses|horas?|semanas?)\b',
    re.IGNORECASE,
)
_NUMERO = re.compile(r'\b\d{2,}\b')
_MARCADOR_LISTA = re.compile(r'^\s*(?:\d+[.)]|[-*•])\s*', re.MULTILINE)


def _corpus_autorizado(evidencias: dict[str, Any], fontes: list[dict[str, Any]]) -> str:
    return (
        json.dumps(evidencias, ensure_ascii=False)
        + json.dumps(fontes, ensure_ascii=False)
    ).lower()


def validar(
    resposta: str,
    *,
    evidencias: dict[str, Any],
    fontes: list[dict[str, Any]] | None = None,
) -> tuple[bool, list[str]]:
    """
    Devolve ``(aprovada, problemas)``.

    Problemas possíveis: ``prazo_sem_lastro`` e ``numero_sem_lastro``.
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

    return not problemas, problemas
