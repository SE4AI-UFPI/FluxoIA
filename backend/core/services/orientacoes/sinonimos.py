"""Expansão de termos por sinônimos cadastrados no admin."""

from ...models import SinonimoOrientacao
from .normalizacao import normalizar, tokenizar


def mapa_de_sinonimos() -> dict[str, frozenset[str]]:
    """Carrega o mapa ``variação -> grupo`` (vazio quando não há cadastro)."""
    return SinonimoOrientacao.mapa()


def expandir_tokens(
    tokens: list[str],
    *,
    mapa: dict[str, frozenset[str]] | None = None,
) -> list[str]:
    """
    Acrescenta aos tokens consultados as variações equivalentes cadastradas.

    ``interdicao`` passa a cobrir ``bloqueio``/``fechar`` quando existe um
    sinônimo ligando as expressões. A expansão é feita por expressão completa e
    por token isolado, para funcionar tanto com termos compostos quanto com
    palavras soltas.
    """
    if not tokens:
        return []

    mapa = mapa if mapa is not None else mapa_de_sinonimos()
    if not mapa:
        return list(dict.fromkeys(tokens))

    expandidos: dict[str, None] = {}
    for token in tokens:
        expandidos.setdefault(token, None)
        grupo = mapa.get(token)
        if not grupo:
            continue
        for variacao in grupo:
            for pedaco in tokenizar(variacao):
                expandidos.setdefault(pedaco, None)

    return list(expandidos)


def expandir_expressao(texto: str, *, mapa: dict[str, frozenset[str]] | None = None) -> list[str]:
    """Expande os termos de uma expressão livre já normalizada."""
    mapa = mapa if mapa is not None else mapa_de_sinonimos()
    if not mapa:
        return tokenizar(texto)

    tokens = tokenizar(texto)
    expressao = normalizar(texto)
    grupo = mapa.get(expressao)
    if grupo:
        for variacao in grupo:
            tokens.extend(tokenizar(variacao))
    return expandir_tokens(tokens, mapa=mapa)
