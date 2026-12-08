"""
Rate limiting do módulo de Orientações.

Usa o alias de cache ``throttle`` (Redis quando ``REDIS_URL`` existe, senão
DatabaseCache) para que os contadores sejam compartilhados entre workers — o
cache ``default`` do projeto continua sendo o LocMemCache histórico e não é
afetado por este módulo.
"""

from django.core.cache import caches
from rest_framework.throttling import SimpleRateThrottle

HEADER_SESSAO = 'X-Sessao-Orientacao'
TAMANHO_MAXIMO_SESSAO = 64


class _ThrottleComCacheDedicado(SimpleRateThrottle):
    """Base: todos os contadores de Orientações vivem no cache ``throttle``."""

    @property
    def cache(self):  # type: ignore[override]
        return caches['throttle']

    def criar_chave(self, ident: str) -> str:
        return self.cache_format % {'scope': self.scope, 'ident': ident}

    @staticmethod
    def sessao_do_request(request) -> str:
        """Identificador anônimo enviado pelo frontend (armazenado em localStorage)."""

        cabecalho = ''
        try:
            cabecalho = request.headers.get(HEADER_SESSAO, '') or ''
        except AttributeError:  # pragma: no cover - requisições sem headers
            cabecalho = ''
        sessao = ''.join(filter(str.isalnum, cabecalho))[:TAMANHO_MAXIMO_SESSAO]
        return sessao


class OrientacaoSessaoThrottle(_ThrottleComCacheDedicado):
    """Limite por sessão do navegador (padrão 10/min, configurável)."""

    scope = 'orientacoes_sessao'

    def get_cache_key(self, request, view):
        sessao = self.sessao_do_request(request)
        if not sessao:
            # Sem identificador de sessão, o limite por IP cobre o abuso.
            sessao = f'ip-{self.get_ident(request)}'
        return self.criar_chave(f'sessao-{sessao}')


class OrientacaoIPThrottle(_ThrottleComCacheDedicado):
    """
    Limite por IP, mais folgado que o de sessão.

    Órgãos públicos costumam ter muitos servidores atrás do mesmo NAT: um teto
    baixo por IP bloquearia o atendimento inteiro.
    """

    scope = 'orientacoes_ip'

    def get_cache_key(self, request, view):
        return self.criar_chave(f'ip-{self.get_ident(request)}')
