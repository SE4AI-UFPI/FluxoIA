"""
Desambiguação quando a busca encontra mais de um processo (ou um só, com ressalva).

Desenho acordado com a equipe: em vez de "É sobre X? Sim/Não", o assistente
apresenta de 2 a 3 candidatos — cada um com uma linha de escopo (o objetivo do
processo) — e a opção **"Nenhum destes"**, com o mesmo peso visual, que leva ao
fluxo "avisar que falta este processo".
"""

from __future__ import annotations

from typing import Any

from .normalizacao import tokenizar

MAXIMO_OPCOES = 3
ACAO_PROCESSO = 'processo'
ACAO_NENHUM = 'nenhum'
NOME_NENHUM = 'Nenhum destes'
ESCOPO_NENHUM = (
    'O processo que você precisa ainda não está publicado no FluxoIA. '
    'Ao escolher esta opção, registramos a lacuna para a equipe responsável.'
)

CONFIRMACOES_POSITIVAS = frozenset(
    {'sim', 's', 'isso', 'esse', 'essa', 'este', 'esta', 'correto', 'certo', 'exato', 'positivo'}
)
NEGACOES = frozenset(
    {'nao', 'nenhum', 'nenhuma', 'outro', 'outra', 'nada', 'errado', 'incorreto'}
)


def escopo_do_processo(processo) -> str:
    """
    Linha de escopo exibida na opção.

    Usa o objetivo cadastrado; sem objetivo, cai para nome + setor responsável.
    O script de avaliação lista os processos que dependem desse fallback.
    """
    objetivo = (processo.objetivo or '').strip()
    if objetivo:
        return objetivo
    setor = (processo.setor or '').strip()
    if setor:
        return f'{processo.nome} — responsável: {setor}'
    return processo.nome


def montar_opcoes(candidatos) -> list[dict[str, Any]]:
    """Opções clicáveis: até 3 processos + a opção "Nenhum destes"."""
    opcoes: list[dict[str, Any]] = []

    for candidato in candidatos[:MAXIMO_OPCOES]:
        processo = candidato.processo
        opcoes.append(
            {
                'processo_id': str(processo.id),
                'nome': processo.nome,
                'setor': processo.setor,
                'secretaria': processo.secretaria,
                'escopo': escopo_do_processo(processo),
                'score': round(float(candidato.score), 3),
                'acao': ACAO_PROCESSO,
            }
        )

    opcoes.append(
        {
            'processo_id': None,
            'nome': NOME_NENHUM,
            'setor': '',
            'secretaria': '',
            'escopo': ESCOPO_NENHUM,
            'score': 0.0,
            'acao': ACAO_NENHUM,
        }
    )
    return opcoes


def texto_pergunta(opcoes: list[dict[str, Any]]) -> str:
    """Texto de apoio para clientes que exibem apenas texto (fallback/API)."""
    candidatos = [opcao for opcao in opcoes if opcao.get('acao') == ACAO_PROCESSO]

    linhas: list[str] = []
    for indice, opcao in enumerate(opcoes, start=1):
        setor = f' — {opcao["setor"]}' if opcao.get('setor') else ''
        linhas.append(f'{indice}. {opcao["nome"]}{setor}')
        if opcao.get('escopo'):
            linhas.append(f'   {opcao["escopo"]}')

    abertura = (
        'Encontrei um processo oficial parecido com a sua situação.'
        if len(candidatos) == 1
        else 'Encontrei mais de um processo oficial parecido com a sua situação.'
    )

    return (
        f'{abertura} Qual deles corresponde ao que você precisa?\n\n'
        + '\n'.join(linhas)
        + '\n\nSe o processo que você precisa não estiver na lista, escolha "Nenhum destes" '
        'para registrarmos a lacuna.'
    )


def resolver_escolha(texto: str, opcoes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """
    Interpreta a resposta do colaborador.

    Aceita o identificador do processo, o número da opção, o nome digitado
    livremente, uma confirmação (``sim``) e a recusa (``nenhum``/``não``).
    """
    if not opcoes:
        return None

    limpo = (texto or '').strip()
    if not limpo:
        return None

    for opcao in opcoes:
        if opcao.get('processo_id') and opcao['processo_id'] in limpo:
            return opcao

    if limpo.isdigit():
        indice = int(limpo)
        if 1 <= indice <= len(opcoes):
            return opcoes[indice - 1]

    tokens = set(tokenizar(limpo))

    if tokens & NEGACOES:
        return next((opcao for opcao in opcoes if opcao.get('acao') == ACAO_NENHUM), None)

    if tokens & CONFIRMACOES_POSITIVAS:
        return next((opcao for opcao in opcoes if opcao.get('acao') == ACAO_PROCESSO), None)

    melhor: dict[str, Any] | None = None
    melhor_score = 0.0
    for opcao in opcoes:
        if opcao.get('acao') != ACAO_PROCESSO:
            continue
        tokens_nome = set(tokenizar(opcao.get('nome', '')))
        if not tokens_nome:
            continue
        interseccao = tokens & tokens_nome
        if not interseccao:
            continue
        score = len(interseccao) / len(tokens_nome)
        if score > melhor_score:
            melhor, melhor_score = opcao, score

    if melhor is not None and melhor_score >= 0.34:
        return melhor
    return None
