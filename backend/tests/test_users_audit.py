import pytest
from rest_framework.test import APIClient

from core.models import CategoriaEvento, EventoAuditoria, PapelUsuario, User


@pytest.mark.django_db
class TestAuditoriaDeUsuarios:
    def setup_method(self):
        self.admin = User.objects.create_superuser(
            email='admin-auditoria@example.test',
            nome='Admin Auditoria',
            password='AdminPassword@123',
        )
        self.alvo = User.objects.create_user(
            email='alvo@example.test',
            nome='Servidor Alvo',
            password='Password@123',
            papel=PapelUsuario.OPERACIONAL,
            setor='SDU: Protocolo',
        )

        self.client = APIClient()
        login = self.client.post(
            '/api/auth/login/',
            {'email': self.admin.email, 'password': 'AdminPassword@123'},
            format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def _evento_mais_recente(self) -> EventoAuditoria:
        return EventoAuditoria.objects.filter(
            categoria=CategoriaEvento.USUARIOS,
            alvo_email=self.alvo.email,
        ).first()

    def test_desativacao_registra_acao_propria(self):
        resposta = self.client.patch(
            f'/api/usuarios/{self.alvo.id}/',
            {'is_active': False},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        assert self._evento_mais_recente().acao == 'usuario_desativado'

    def test_ativacao_registra_acao_propria(self):
        self.alvo.is_active = False
        self.alvo.save(update_fields=['is_active'])

        resposta = self.client.patch(
            f'/api/usuarios/{self.alvo.id}/',
            {'is_active': True},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        assert self._evento_mais_recente().acao == 'usuario_ativado'

    def test_edicao_cadastral_continua_como_atualizacao(self):
        resposta = self.client.patch(
            f'/api/usuarios/{self.alvo.id}/',
            {'cargo': 'Analista'},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        assert self._evento_mais_recente().acao == 'usuario_atualizado'

    def test_criacao_registra_auditoria(self):
        resposta = self.client.post(
            '/api/usuarios/',
            {
                'nome': 'Novo Auditorado',
                'email': 'novo.auditorado@example.test',
                'papel': PapelUsuario.OPERACIONAL,
                'secretaria': 'SDU Leste',
                'setor': 'SDU: Protocolo',
                'password': 'SenhaForte@123',
            },
            format='json',
        )

        assert resposta.status_code == 201, resposta.data
        evento = EventoAuditoria.objects.filter(
            categoria=CategoriaEvento.USUARIOS,
            acao='usuario_criado',
            alvo_email='novo.auditorado@example.test',
        ).first()
        assert evento is not None
        assert evento.ator_email == self.admin.email
