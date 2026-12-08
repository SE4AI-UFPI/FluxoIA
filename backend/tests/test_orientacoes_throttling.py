"""Testes de rate limiting e do system check de cache."""

from django.core.cache import caches
from django.test import RequestFactory

from core import checks
from core.throttling import OrientacaoIPThrottle, OrientacaoSessaoThrottle

IP = '203.0.113.10'


def _request(**extra):
    return RequestFactory().post('/api/orientacoes/consultas/', REMOTE_ADDR=IP, **extra)


class TestThrottles:
    def test_usa_cache_dedicado_de_throttle(self):
        assert OrientacaoIPThrottle().cache is caches['throttle']
        assert OrientacaoSessaoThrottle().cache is caches['throttle']

    def test_limite_por_ip(self):
        throttle = OrientacaoIPThrottle()
        throttle.num_requests = 2
        throttle.duration = 60
        request = _request()

        assert throttle.allow_request(request, None) is True
        assert throttle.allow_request(request, None) is True
        assert throttle.allow_request(request, None) is False

    def test_ips_diferentes_tem_contadores_proprios(self):
        throttle = OrientacaoIPThrottle()
        throttle.num_requests = 1
        throttle.duration = 60

        outra = RequestFactory().post('/api/orientacoes/consultas/', REMOTE_ADDR='198.51.100.7')

        assert throttle.allow_request(_request(), None) is True
        assert throttle.allow_request(outra, None) is True

    def test_chave_por_sessao(self):
        throttle = OrientacaoSessaoThrottle()

        primeira = throttle.get_cache_key(_request(HTTP_X_SESSAO_ORIENTACAO='sessao-abc'), None)
        segunda = throttle.get_cache_key(_request(HTTP_X_SESSAO_ORIENTACAO='sessao-xyz'), None)

        assert primeira != segunda
        assert 'sessao' in primeira

    def test_sem_cabecalho_a_sessao_cai_para_o_ip(self):
        throttle = OrientacaoSessaoThrottle()

        chave = throttle.get_cache_key(_request(), None)

        assert IP.replace('.', '-') in chave or 'ip-' in chave


class TestSystemCheck:
    def test_avisa_quando_producao_usa_locmem(self, settings):
        settings.ORIENTACOES_ENABLED = True
        settings.DEBUG = False
        settings.CACHES = {
            **settings.CACHES,
            'throttle': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'x'},
        }

        avisos = checks.orientacoes_cache_de_throttle(None)

        assert len(avisos) == 1
        assert avisos[0].id == 'orientacoes.W001'

    def test_nao_avisa_com_cache_compartilhado(self, settings):
        settings.ORIENTACOES_ENABLED = True
        settings.DEBUG = False
        settings.CACHES = {
            **settings.CACHES,
            'throttle': {
                'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
                'LOCATION': 'orientacoes_throttle_cache',
            },
        }

        assert checks.orientacoes_cache_de_throttle(None) == []

    def test_nao_avisa_com_modulo_desligado(self, settings):
        settings.ORIENTACOES_ENABLED = False
        settings.DEBUG = False

        assert checks.orientacoes_cache_de_throttle(None) == []

    def test_nao_avisa_em_debug(self, settings):
        settings.ORIENTACOES_ENABLED = True
        settings.DEBUG = True

        assert checks.orientacoes_cache_de_throttle(None) == []
