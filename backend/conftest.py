import pytest
from django.core.cache import caches


@pytest.fixture(autouse=True)
def hasher_rapido_em_testes(settings):
    """PBKDF2 padrão deixa a suíte lenta; hash simples é suficiente em testes."""
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.fixture(autouse=True)
def configuracoes_de_orientacoes(settings):
    """
    Isola o módulo de Orientações nos testes.

    * O alias ``throttle`` vira LocMemCache (o DatabaseCache padrão exigiria a
      tabela criada por ``createcachetable`` e poluiria o banco de teste).
    * O LLM é desligado para manter a suíte rápida e sem dependência de rede.
    """
    settings.CACHES = {
        **settings.CACHES,
        'throttle': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'orientacoes-throttle-test',
        },
    }
    settings.ORIENTACOES_USAR_LLM = False
    caches['throttle'].clear()

    yield

