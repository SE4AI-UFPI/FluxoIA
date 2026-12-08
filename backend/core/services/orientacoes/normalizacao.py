"""Normalização de texto em português para busca e comparação de termos."""

import re
import unicodedata

#: Palavras muito frequentes que não ajudam a identificar um processo.
STOPWORDS = frozenset(
    {
        'a', 'ao', 'aos', 'aquela', 'aquele', 'as', 'ate', 'com', 'como', 'da',
        'das', 'de', 'dela', 'dele', 'depois', 'do', 'dos', 'e', 'ela', 'ele',
        'em', 'entre', 'era', 'essa', 'esse', 'esta', 'este', 'eu', 'foi', 'ha',
        'isso', 'isto', 'ja', 'mais', 'mas', 'me', 'mesmo', 'meu', 'minha', 'muito',
        'na', 'nao', 'nas', 'nem', 'no', 'nos', 'nossa', 'nosso', 'num', 'o', 'os',
        'ou', 'para', 'pela', 'pelo', 'por', 'pra', 'pro', 'qual', 'quando', 'que',
        'quem', 'se', 'sem', 'ser', 'seu', 'sou', 'sua', 'tambem', 'tem', 'tenho',
        'ter', 'um', 'uma', 'voce', 'vou', 'preciso', 'quero', 'gostaria', 'saber',
        'favor', 'porfavor', 'oi', 'ola', 'bom', 'boa', 'dia', 'tarde', 'noite',
    }
)

_PONTUACAO = re.compile(r'[^0-9a-z\s]', re.UNICODE)
_ESPACOS = re.compile(r'\s+')


def remover_acentos(texto: str) -> str:
    """Converte ``orientação`` em ``orientacao`` preservando o restante do texto."""
    decomposto = unicodedata.normalize('NFKD', texto or '')
    return ''.join(caractere for caractere in decomposto if not unicodedata.combining(caractere))


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos, sem pontuação e com espaços colapsados."""
    if not texto:
        return ''
    base = remover_acentos(str(texto)).lower()
    base = _PONTUACAO.sub(' ', base)
    return _ESPACOS.sub(' ', base).strip()


def singularizar(token: str) -> str:
    """Redução conservadora de plural (``documentos`` -> ``documento``)."""
    if len(token) <= 4:
        return token
    if token.endswith('oes'):
        return f'{token[:-3]}ao'
    if token.endswith('ais'):
        return f'{token[:-3]}al'
    if token.endswith('eis'):
        return f'{token[:-3]}el'
    if token.endswith('ns'):
        return f'{token[:-2]}m'
    if token.endswith('s') and not token.endswith('ss'):
        return token[:-1]
    return token


def tokenizar(texto: str, *, remover_stopwords: bool = True) -> list[str]:
    """Devolve os radicais singulares dos tokens relevantes."""
    tokens: list[str] = []
    for bruto in normalizar(texto).split():
        if len(bruto) < 3:
            continue
        if remover_stopwords and bruto in STOPWORDS:
            continue
        tokens.append(singularizar(bruto))
    return tokens


def tokens_unicos(texto: str, *, remover_stopwords: bool = True) -> list[str]:
    """Como :func:`tokenizar`, mas sem repetições e preservando a ordem."""
    vistos: dict[str, None] = {}
    for token in tokenizar(texto, remover_stopwords=remover_stopwords):
        vistos.setdefault(token, None)
    return list(vistos)
