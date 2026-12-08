"""Verificações de configuração do Django específicas do projeto."""

from django.conf import settings
from django.core.cache import caches
from django.core.checks import Warning, register


@register()
def orientacoes_cache_de_throttle(app_configs, **kwargs):
    """
    Avisa quando o rate limit das Orientações roda em cache local com DEBUG desligado.

    ``LocMemCache`` mantém os contadores por processo: com mais de um worker o
    limite efetivo passa a ser ``limite x número_de_workers``.
    """
    avisos = []

    if not getattr(settings, 'ORIENTACOES_ENABLED', False):
        return avisos
    if getattr(settings, 'DEBUG', True):
        return avisos

    try:
        backend = caches['throttle']
    except Exception:  # pragma: no cover - configuração ausente é outro problema
        return avisos

    nome_backend = f'{backend.__class__.__module__}.{backend.__class__.__qualname__}'
    if 'locmem' in nome_backend.lower():
        avisos.append(
            Warning(
                'Orientações está habilitado em produção com LocMemCache no alias "throttle".',
                hint=(
                    'Os contadores de rate limit não são compartilhados entre workers. '
                    'Defina REDIS_URL (RedisCache) ou remova a sobrescrita de CACHES para '
                    'usar o DatabaseCache padrão do projeto.'
                ),
                id='orientacoes.W001',
            )
        )

    return avisos
