"""Perguntas de desambiguação quando a busca encontra mais de um processo."""

from __future__ import annotations

from typing import Any

from .normalizacao import tokenizar

MAXIMO_OPCOES = 4


def montar_opcoes(candidatos) -> list[dict[str, Any]]:
    """Opções clicáveis apresentadas ao cidadão."""
    opcoes: list[dict[str, Any]] = []
    for candidato in candidatos[:MAXIMO_OPCOES]:
        processo = candidato.processo
        opcoes.append(
            {
                'processo_id': str(processo.id),
                'nome': processo.nome,
                'setor': processo.setor,
                'secretaria': processo.secretaria,
                'score': round(float(candidato.score), 3),
            }
        )
    return opcoes


def texto_pergunta(opcoes: list[dict[str, Any]]) -> str:
    """Texto da pergunta de desambiguação."""
    linhas = '\n'.join(
        f'{indice}. {opcao["nome"]}' + (f' — {opcao["setor"]}' if opcao.get('setor') else '')
        for indice, opcao in enumerate(opcoes, start=1)
    )
    return (
        'Encontrei mais de um processo oficial parecido com a sua situação. '
        'Qual deles corresponde ao que você precisa?\n\n'
        f'{linhas}\n\n'
        'Se nenhum for o caso, descreva com outras palavras o serviço que você procura.'
    )


def texto_confirmacao(opcao: dict[str, Any]) -> str:
    """
    Pergunta de confirmação usada quando só há um candidato plausível.

    Evita responder sobre o processo errado sem simplesmente dizer "não encontrei":
    o cidadão confirma ou reformula.
    """
    complemento = f' ({opcao["setor"]})' if opcao.get('setor') else ''
    return (
        'Encontrei um processo oficial que parece ser o que você procura: '
        f'**{opcao["nome"]}**{complemento}.\n\n'
        '1. Sim, é sobre isso\n'
        '2. Não, é outro assunto\n\n'
        'Se for outro assunto, descreva com outras palavras o serviço que você precisa.'
    )


CONFIRMACOES_POSITIVAS = frozenset(
    {'sim', 's', 'isso', 'esse', 'essa', 'este', 'esta', 'correto', 'certo', 'exato', 'positivo'}
)


def resolver_escolha(texto: str, opcoes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """
    Interpreta a resposta do cidadão.

    Aceita o identificador do processo, o número da opção (``2``), uma confirmação
    (``sim``) ou o nome do processo digitado livremente.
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

    tokens_escolha = set(tokenizar(limpo))
    if tokens_escolha & CONFIRMACOES_POSITIVAS:
        return opcoes[0]

    if tokens_escolha & {'nao', 'outro', 'outra', 'nada'}:
        return None

    melhor: dict[str, Any] | None = None
    melhor_score = 0.0
    for opcao in opcoes:
        tokens_nome = set(tokenizar(opcao.get('nome', '')))
        if not tokens_nome:
            continue
        interseccao = tokens_escolha & tokens_nome
        if not interseccao:
            continue
        score = len(interseccao) / len(tokens_nome)
        if score > melhor_score:
            melhor, melhor_score = opcao, score

    if melhor is not None and melhor_score >= 0.34:
        return melhor
    return None
