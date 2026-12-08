"""Redação da resposta a partir do pacote de evidências oficiais."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

PROMPT_DIR = Path(__file__).resolve().parent / 'prompts'
PROMPT_VERSAO = 'redator_v1.txt'

#: Etapas já numeradas na entrevista (ex.: ``2.1 Arquivar...``) não recebem
#: numeração duplicada na resposta.
_NOME_JA_NUMERADO = re.compile(r'^\d+(?:\.\d+)*[.)]?\s')


def carregar_prompt(nome: str = PROMPT_VERSAO) -> str:
    """Prompt versionado em arquivo — permite revisão sem alterar código."""
    caminho = PROMPT_DIR / nome
    try:
        return caminho.read_text(encoding='utf-8')
    except OSError:  # pragma: no cover - arquivo versionado no repositório
        logger.warning('Prompt %s não encontrado; usando instruções mínimas.', nome)
        return 'Responda apenas com base em EVIDENCIAS, sem inventar dados.'


def _fmt_data(valor) -> str:
    if not valor:
        return 'data não registrada'
    try:
        return timezone.localtime(valor).strftime('%d/%m/%Y')
    except (ValueError, AttributeError):  # pragma: no cover
        return str(valor)


def linha_base_oficial(processo, fontes: list[dict[str, Any]]) -> str:
    fonte = fontes[0] if fontes else {}
    versao = fonte.get('versao') or 'não informada'
    return f'Base oficial: {processo.nome}, versão {versao}, validada em {fonte.get("validada_em") or "data não registrada"}.'


def montar_fontes(processo, indice) -> list[dict[str, Any]]:
    """Referências exibidas ao colaborador (rastreabilidade da resposta)."""
    return [
        {
            'processo_id': str(processo.id),
            'processo': processo.nome,
            'codigo': processo.codigo or '',
            'setor': processo.setor,
            'versao': indice.versao_numero or '',
            'validada_em': _fmt_data(processo.publicado_em),
            'em_revisao': bool(indice.em_revisao),
        }
    ]


def redigir_template(*, processo, evidencias: dict[str, Any], fontes: list[dict[str, Any]]) -> str:
    """Resposta determinística — usada como fallback e como base de testes."""
    blocos: list[str] = []
    abertura = f'**{processo.nome}**'
    if processo.codigo:
        abertura += f' ({processo.codigo})'
    abertura += f' — {processo.setor}.'
    blocos.append(abertura)

    if evidencias.get('resumo'):
        blocos.append(evidencias['resumo'])

    passos = evidencias.get('passos') or []
    if passos:
        linhas = []
        for passo in passos:
            raia = f' ({passo["raia"]})' if passo.get('raia') else ''
            nome = (passo.get('nome') or '').strip()
            prefixo = '' if _NOME_JA_NUMERADO.match(nome) else f'{passo["ordem"]}. '
            linhas.append(f'{prefixo}{nome}{raia}')
        blocos.append('**Etapas, na ordem**\n' + '\n'.join(linhas))
    else:
        blocos.append('**Etapas, na ordem**\nNão consta na base oficial.')

    documentos = evidencias.get('documentos') or []
    if documentos:
        blocos.append('**Documentos necessários**\n' + '\n'.join(f'- {item}' for item in documentos))
    else:
        blocos.append('**Documentos necessários**\nNão consta na base oficial.')

    blocos.append(f'**Prazo**\n{evidencias.get("prazo") or "Não consta na base oficial."}')

    condicoes = evidencias.get('condicoes') or []
    if condicoes:
        blocos.append('**Decisões previstas**\n' + '\n'.join(f'- {item}' for item in condicoes))

    if evidencias.get('informacoes_gerais'):
        blocos.append(f'**Informações gerais**\n{evidencias["informacoes_gerais"]}')

    if evidencias.get('sistemas'):
        blocos.append('**Sistemas utilizados**\n' + '\n'.join(f'- {item}' for item in evidencias['sistemas']))

    if evidencias.get('taxas'):
        blocos.append('**Taxas**\n' + '\n'.join(f'- {item}' for item in evidencias['taxas']))

    if fontes and fontes[0].get('em_revisao'):
        blocos.append(
            '> Observação: este processo está em revisão interna. A orientação acima usa a '
            'versão publicada, que continua valendo até a publicação de uma nova versão.'
        )

    blocos.append('---\n' + linha_base_oficial(processo, fontes))
    return '\n\n'.join(blocos)


def redigir(
    *,
    processo,
    evidencias: dict[str, Any],
    fontes: list[dict[str, Any]],
) -> str:
    """Tenta redigir com o LLM; em qualquer falha devolve a versão determinística."""
    fallback = redigir_template(processo=processo, evidencias=evidencias, fontes=fontes)

    if not getattr(settings, 'ORIENTACOES_USAR_LLM', True):
        return fallback

    from ..llm_client import LLMClient

    user_prompt = (
        f'EVIDENCIAS (JSON):\n{json.dumps(evidencias, ensure_ascii=False, indent=2)}\n\n'
        f'FONTES:\n{json.dumps(fontes, ensure_ascii=False, indent=2)}\n\n'
        'Redija a orientação para o colaborador seguindo as regras.'
    )

    try:
        resultado = LLMClient().gerar_completacao(
            system_prompt=carregar_prompt(),
            user_prompt=user_prompt,
            temperature=0.1,
        )
    except Exception as erro:  # noqa: BLE001 - degradação controlada
        logger.info('Redação por LLM indisponível: %s', erro)
        return fallback

    texto = (resultado.content or '').strip()
    return texto or fallback
