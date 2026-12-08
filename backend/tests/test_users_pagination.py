import pytest
from rest_framework.test import APIClient

from core.models import PapelUsuario, User

TOTAL_USUARIOS = 25


@pytest.mark.django_db
class TestPaginacaoUsuarios:
    def setup_method(self):
        self.admin = User.objects.create_superuser(
            email='admin-paginacao@example.test',
            nome='Admin Paginacao',
            password='AdminPassword@123',
        )
        for indice in range(1, TOTAL_USUARIOS + 1):
            User.objects.create_user(
                email=f'servidor{indice:02d}@example.test',
                nome=f'Servidor {indice:02d}',
                password='Password@123',
                papel=PapelUsuario.OPERACIONAL,
                secretaria='SDU Leste' if indice % 2 == 0 else 'SECTI',
                setor='SDU: Protocolo',
                matricula=f'MAT-{indice:04d}',
                is_active=indice % 5 != 0,
            )

        self.client = APIClient()
        login = self.client.post(
            '/api/auth/login/',
            {'email': self.admin.email, 'password': 'AdminPassword@123'},
            format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_pagina_padrao_traz_dez_registros_e_total_correto(self):
        res = self.client.get('/api/usuarios/')

        assert res.status_code == 200
        assert res.data['count'] == TOTAL_USUARIOS + 1
        assert res.data['pagina'] == 1
        assert res.data['tamanho_pagina'] == 10
        assert res.data['total_paginas'] == 3
        assert len(res.data['results']) == 10
        assert res.data['next'] is not None
        assert res.data['previous'] is None

    def test_tamanho_de_pagina_aceita_apenas_valores_da_interface(self):
        vinte = self.client.get('/api/usuarios/?page_size=20')
        assert len(vinte.data['results']) == 20
        assert vinte.data['tamanho_pagina'] == 20

        invalido = self.client.get('/api/usuarios/?page_size=999')
        assert invalido.data['tamanho_pagina'] == 10
        assert len(invalido.data['results']) == 10

    def test_segunda_pagina_mantem_filtros_aplicados(self):
        res = self.client.get('/api/usuarios/?page_size=20&page=2&papel=operacional')

        assert res.status_code == 200
        assert res.data['pagina'] == 2
        assert res.data['count'] == TOTAL_USUARIOS
        assert len(res.data['results']) == 5
        assert res.data['next'] is None

    def test_filtros_por_nome_email_matricula_e_unidade(self):
        por_nome = self.client.get('/api/usuarios/?nome=Servidor 07')
        assert [item['nome'] for item in por_nome.data['results']] == ['Servidor 07']

        por_email = self.client.get('/api/usuarios/?email=servidor08@example.test')
        assert por_email.data['count'] == 1

        por_matricula = self.client.get('/api/usuarios/?matricula=MAT-0009')
        assert por_matricula.data['results'][0]['matricula'] == 'MAT-0009'

        por_unidade = self.client.get('/api/usuarios/?unidade=SECTI&page_size=50')
        assert por_unidade.data['count'] == 13

    def test_totais_filtrados_refletem_apenas_o_conjunto_filtrado(self):
        inativos = self.client.get('/api/usuarios/?is_active=false&page_size=50')

        assert inativos.data['count'] == 5
        assert inativos.data['totais_filtrados'] == {'ativos': 0, 'inativos': 5}

        todos = self.client.get('/api/usuarios/?page_size=50')
        assert todos.data['totais_filtrados']['ativos'] == TOTAL_USUARIOS + 1 - 5
        assert todos.data['totais_filtrados']['inativos'] == 5

    def test_ordenacao_por_nome_cadastro_perfil_e_status(self):
        ascendente = self.client.get('/api/usuarios/?ordering=nome&page_size=50')
        nomes = [item['nome'] for item in ascendente.data['results']]
        assert nomes == sorted(nomes, key=str.lower)

        descendente = self.client.get('/api/usuarios/?ordering=-nome&page_size=50')
        assert descendente.data['results'][0]['nome'] == 'Servidor 25'

        por_perfil = self.client.get('/api/usuarios/?ordering=perfil&page_size=50')
        papeis = [item['papel'] for item in por_perfil.data['results']]
        assert papeis == sorted(papeis)

        por_status = self.client.get('/api/usuarios/?ordering=status&page_size=50')
        status = [item['is_active'] for item in por_status.data['results']]
        assert status == sorted(status)

    def test_ordenacao_invalida_usa_padrao_por_nome(self):
        res = self.client.get('/api/usuarios/?ordering=senha&page_size=50')
        nomes = [item['nome'] for item in res.data['results']]
        assert nomes == sorted(nomes, key=str.lower)

    def test_login_atualiza_ultimo_acesso(self):
        usuario = User.objects.get(email='servidor01@example.test')
        assert usuario.ultimo_acesso is None

        resposta = APIClient().post(
            '/api/auth/login/',
            {'email': usuario.email, 'password': 'Password@123'},
            format='json',
        )
        assert resposta.status_code == 200

        usuario.refresh_from_db()
        assert usuario.ultimo_acesso is not None

    def test_resumo_informa_total_geral_de_usuarios(self):
        res = self.client.get('/api/admin/resumo/')

        assert res.status_code == 200
        assert res.data['total_usuarios'] == TOTAL_USUARIOS + 1
