from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import (
    Notificacao,
    PapelUsuario,
    PrioridadeDemanda,
    Processo,
    StatusProcesso,
    User,
)
from core.services import prazo_service

SETOR = 'SDU: Protocolo'


def _usuario(email: str, nome: str, papel: str) -> User:
    return User.objects.create_user(
        email=email, nome=nome, password='Password@123', papel=papel,
        secretaria='SDU', setor=SETOR, setores_vinculados=[SETOR],
    )


def _autenticar(usuario: User) -> APIClient:
    client = APIClient()
    resposta = client.post(
        '/api/auth/login/', {'email': usuario.email, 'password': 'Password@123'}, format='json',
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resposta.data['access']}")
    return client


def _demanda(usuario: User, *, prazo=None, status=StatusProcesso.EM_MODELAGEM) -> Processo:
    return Processo.objects.create(
        nome='Demanda de teste',
        setor=SETOR,
        objetivo='Objetivo',
        criado_por=usuario,
        responsavel=usuario,
        status=status,
        prazo=prazo,
    )


@pytest.mark.django_db
class TestDemandasOperacionais:
    def setup_method(self):
        self.supervisor = _usuario('sup.demanda@example.test', 'Sup', PapelUsuario.SUPERVISOR)
        self.operacional = _usuario('op.demanda@example.test', 'Op', PapelUsuario.OPERACIONAL)

    def test_supervisor_cria_demanda_com_prioridade_e_prazo(self):
        client = _autenticar(self.supervisor)
        prazo = (timezone.localdate() + timedelta(days=10)).isoformat()

        resposta = client.post(
            '/api/processos/',
            {
                'nome': 'Revisão de protocolo',
                'setor': SETOR,
                'objetivo': 'Padronizar',
                'responsavel': str(self.operacional.id),
                'prioridade': PrioridadeDemanda.ALTA,
                'prazo': prazo,
            },
            format='json',
        )

        assert resposta.status_code == 201, resposta.data
        processo = Processo.objects.get(pk=resposta.data['id'])
        assert processo.prioridade == PrioridadeDemanda.ALTA
        assert processo.prazo.isoformat() == prazo

    @pytest.mark.parametrize(
        'dias,prazo_nulo,esperado',
        [
            (-3, False, prazo_service.PRAZO_VENCIDO),
            (0, False, prazo_service.PRAZO_PROXIMO),
            (2, False, prazo_service.PRAZO_PROXIMO),
            (5, False, prazo_service.PRAZO_NO_PRAZO),
            (0, True, prazo_service.SEM_PRAZO),
        ],
    )
    def test_classificacao_de_prazo(self, dias, prazo_nulo, esperado):
        hoje = timezone.localdate()
        prazo = None if prazo_nulo else hoje + timedelta(days=dias)

        assert prazo_service.classificar_prazo(prazo, hoje) == esperado

    def test_alertas_cobrem_vencidos_e_proximos_sem_duplicar(self):
        hoje = timezone.localdate()
        _demanda(self.operacional, prazo=hoje - timedelta(days=1))
        _demanda(self.operacional, prazo=hoje + timedelta(days=1))
        _demanda(self.operacional, prazo=hoje + timedelta(days=20))
        _demanda(
            self.operacional,
            prazo=hoje - timedelta(days=1),
            status=StatusProcesso.AGUARDANDO_VALIDACAO,
        )

        criadas = prazo_service.notificar_alertas_de_prazo(usuario=self.operacional)
        assert criadas == 2

        titulos = set(
            Notificacao.objects.filter(destinatario=self.operacional).values_list('titulo', flat=True)
        )
        assert titulos == {'Prazo vencido', 'Prazo próximo do vencimento'}

        repetidas = prazo_service.notificar_alertas_de_prazo(usuario=self.operacional)
        assert repetidas == 0
        assert Notificacao.objects.filter(destinatario=self.operacional).count() == 2

    def test_comando_de_verificacao_de_prazos(self):
        hoje = timezone.localdate()
        _demanda(self.operacional, prazo=hoje - timedelta(days=2))

        call_command('verificar_prazos')

        assert Notificacao.objects.filter(
            destinatario=self.operacional, titulo='Prazo vencido',
        ).exists()
