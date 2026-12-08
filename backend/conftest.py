import pytest


@pytest.fixture(autouse=True)
def hasher_rapido_em_testes(settings):
    """PBKDF2 padrão deixa a suíte lenta; hash simples é suficiente em testes."""
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
