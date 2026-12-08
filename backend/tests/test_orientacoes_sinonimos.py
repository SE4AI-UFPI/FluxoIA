"""Testes do vocabulário de sinônimos (edição restrita à administração)."""

import pytest
from rest_framework.test import APIClient

from core.models import PapelUsuario, SinonimoOrientacao
from tests.orientacoes_suporte import criar_usuario

URL = '/api/admin/sinonimos-orientacao/'


def _autenticar(usuario) -> APIClient:
    client = APIClient()
    resposta = client.post(
        '/api/auth/login/',
        {'email': usuario.email, 'password': 'Password@123'},
        format='json',
    )
    assert resposta.status_code == 200, resposta.data
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resposta.data['access']}")
    return client


@pytest.mark.django_db
class TestSinonimosAdmin:
    def setup_method(self):
        self.admin = criar_usuario('admin.sinonimos@example.test', 'Ana Admin', PapelUsuario.ADMIN)
        self.operacional = criar_usuario(
            'operacional.sinonimos@example.test',
            'Otávio Operacional',
            PapelUsuario.OPERACIONAL,
        )

    def test_admin_cadastra_sinonimo(self):
        client = _autenticar(self.admin)

        resposta = client.post(
            URL,
            {
                'termo': 'Interdição de Via',
                'sinonimos': ['Bloqueio de Rua', 'fechar rua'],
                'observacao': 'Obras em logradouro',
            },
            format='json',
        )

        assert resposta.status_code == 201, resposta.data
        registro = SinonimoOrientacao.objects.get()
        assert registro.termo == 'interdição de via'
        assert registro.sinonimos == ['bloqueio de rua', 'fechar rua']

    def test_operacional_nao_pode_cadastrar(self):
        client = _autenticar(self.operacional)

        resposta = client.post(URL, {'termo': 'teste', 'sinonimos': []}, format='json')

        assert resposta.status_code == 403
        assert SinonimoOrientacao.objects.count() == 0

    def test_visitante_nao_acessa(self):
        resposta = APIClient().get(URL)

        assert resposta.status_code in (401, 403)

    def test_sinonimo_invalido_e_rejeitado(self):
        client = _autenticar(self.admin)

        resposta = client.post(URL, {'termo': 'teste', 'sinonimos': 'nao é lista'}, format='json')

        assert resposta.status_code == 400


@pytest.mark.django_db
class TestSinonimoAmpliaBusca:
    def test_vocabulario_popular_encontra_o_processo_oficial(self):
        from core.services.orientacoes import identificador, indexador
        from tests.orientacoes_suporte import criar_processo, publicar

        revisor = criar_usuario('coordenador.vocab@example.test', 'Carla Coordenadora', PapelUsuario.COORDENADOR)
        processo, versao = criar_processo(
            criado_por=revisor,
            nome='Interdição de via para obras',
            codigo='BPMN-SDU-2026-92001',
            objetivo='Autorizar a interdição de via pública para execução de obras.',
        )
        publicar(processo, versao, revisor)
        indexador.reindexar()

        # Sem sinônimos, a expressão popular do cidadão não encontra o processo.
        assert identificador.buscar('bloqueio de rua') == []

        SinonimoOrientacao.objects.create(
            termo='interdicao de via',
            sinonimos=['bloqueio de rua', 'fechar rua'],
        )

        candidatos = identificador.buscar('bloqueio de rua')

        assert candidatos
        assert candidatos[0].processo.codigo == 'BPMN-SDU-2026-92001'
