import pytest
from django.core import mail
from django.test import override_settings
from rest_framework.test import APIClient

from core.models import (
    HistoricoProcesso,
    Notificacao,
    PapelUsuario,
    Processo,
    StatusProcesso,
    User,
    VersaoFluxoBPMN,
)

EMAIL_LOCMEM = override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    FRONTEND_BASE_URL='http://localhost:5173',
)

SETOR = 'SDU: Protocolo'


def _criar_usuario(email: str, nome: str, papel: str, setor: str = SETOR) -> User:
    return User.objects.create_user(
        email=email,
        nome=nome,
        password='Password@123',
        papel=papel,
        secretaria='SDU',
        setor=setor,
    )


def _autenticar(usuario: User) -> APIClient:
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
class TestFluxoHierarquico:
    def setup_method(self):
        self.supervisor = _criar_usuario('supervisor.fluxo@example.test', 'Sofia Supervisora', PapelUsuario.SUPERVISOR)
        self.operacional = _criar_usuario('operacional.fluxo@example.test', 'Otávio Operacional', PapelUsuario.OPERACIONAL)
        self.coordenador = _criar_usuario('coordenador.fluxo@example.test', 'Carla Coordenadora', PapelUsuario.COORDENADOR)
        self.client_supervisor = _autenticar(self.supervisor)
        self.client_operacional = _autenticar(self.operacional)
        self.client_coordenador = _autenticar(self.coordenador)

    # ------------------------------------------------------------- criação/atribuição
    @EMAIL_LOCMEM
    def test_supervisor_cria_demanda_e_atribui_responsavel(self):
        resposta = self.client_supervisor.post(
            '/api/processos/',
            {
                'nome': 'Concessão de alvará',
                'setor': SETOR,
                'objetivo': 'Padronizar a concessão de alvarás.',
                'responsavel': str(self.operacional.id),
            },
            format='json',
        )

        assert resposta.status_code == 201, resposta.data
        processo = Processo.objects.get(pk=resposta.data['id'])
        assert processo.responsavel_id == self.operacional.id
        assert processo.criado_por_id == self.supervisor.id

        tipos = list(processo.historico.values_list('tipo', flat=True))
        assert tipos[:2] == ['criacao', 'atribuicao']

        notificacao = Notificacao.objects.filter(
            destinatario=self.operacional, processo=processo,
        ).first()
        assert notificacao is not None
        assert notificacao.titulo == 'Nova demanda atribuída a você'
        assert len(mail.outbox) == 1

    def test_supervisor_nao_atribui_responsavel_de_outro_setor(self):
        outro = _criar_usuario(
            'outro.setor@example.test', 'Outro Setor', PapelUsuario.OPERACIONAL, setor='SECTI',
        )

        resposta = self.client_supervisor.post(
            '/api/processos/',
            {
                'nome': 'Demanda fora do escopo',
                'setor': SETOR,
                'objetivo': 'Teste de escopo.',
                'responsavel': str(outro.id),
            },
            format='json',
        )

        assert resposta.status_code == 400
        assert 'responsavel' in resposta.data

    def test_operacional_nao_pode_atribuir_responsavel(self):
        resposta = self.client_operacional.post(
            '/api/processos/',
            {
                'nome': 'Tentativa indevida',
                'setor': SETOR,
                'objetivo': 'Teste.',
                'responsavel': str(self.operacional.id),
            },
            format='json',
        )

        assert resposta.status_code == 403

    def test_lista_de_responsaveis_respeita_escopo_do_supervisor(self):
        _criar_usuario('fora.escopo@example.test', 'Fora Escopo', PapelUsuario.OPERACIONAL, setor='SECTI')

        resposta = self.client_supervisor.get('/api/processos/responsaveis-disponiveis/')

        assert resposta.status_code == 200
        emails = {item['email'] for item in resposta.data}
        assert 'operacional.fluxo@example.test' in emails
        assert 'fora.escopo@example.test' not in emails

    # ------------------------------------------------------------- execução
    def test_responsavel_executa_mapeamento_e_submete(self):
        processo = self._criar_demanda()

        versao = self.client_operacional.post(
            f'/api/processos/{processo.id}/versoes-bpmn/',
            {'bpmn_xml': '<bpmn:definitions />', 'numero_versao': '1.0'},
            format='json',
        )
        assert versao.status_code == 201, versao.data

        # O wizard avança para a etapa de avaliação antes do envio.
        self.client_operacional.patch(
            f'/api/processos/{processo.id}/',
            {'status': 'em_avaliacao', 'etapa_atual': 4},
            format='json',
        )

        envio = self.client_operacional.post(
            f'/api/processos/{processo.id}/submeter/',
            {
                'representa_processo': True,
                'nivel_edicao_necessario': 'nenhuma',
                'nota_precisao_geral': 5,
            },
            format='json',
        )

        assert envio.status_code == 200, envio.data
        processo.refresh_from_db()
        assert processo.status == StatusProcesso.AGUARDANDO_VALIDACAO
        assert processo.historico.filter(tipo='envio').exists()

        assert Notificacao.objects.filter(
            destinatario=self.supervisor, processo=processo, titulo='Processo aguardando homologação',
        ).exists()

    # ------------------------------------------------------------- supervisor
    @EMAIL_LOCMEM
    def test_supervisor_homologa_e_encaminha_ao_coordenador(self):
        processo = self._enviar_para_supervisao()
        mail.outbox.clear()

        resposta = self.client_supervisor.post(
            f'/api/processos/{processo.id}/revisar/',
            {'decisao': 'aprovado', 'parecer': 'Fluxo aderente ao normativo interno.'},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        processo.refresh_from_db()
        assert processo.status == StatusProcesso.APROVADO
        assert processo.aprovado_por_id == self.supervisor.id
        assert processo.aprovado_em is not None
        assert processo.historico.filter(tipo='homologacao').exists()

        assert Notificacao.objects.filter(
            destinatario=self.coordenador, processo=processo,
            titulo='Processo homologado aguardando validação',
        ).exists()
        assert len(mail.outbox) == 1
        assert self.coordenador.email in mail.outbox[0].to

    def test_supervisor_solicita_correcao_exige_justificativa(self):
        processo = self._enviar_para_supervisao()

        sem_parecer = self.client_supervisor.post(
            f'/api/processos/{processo.id}/revisar/',
            {'decisao': 'ajustes_solicitados', 'parecer': ''},
            format='json',
        )
        assert sem_parecer.status_code == 400
        assert 'parecer' in sem_parecer.data

        processo.refresh_from_db()
        assert processo.status == StatusProcesso.AGUARDANDO_VALIDACAO

    @EMAIL_LOCMEM
    def test_supervisor_solicita_correcao_devolve_edicao_ao_responsavel(self):
        processo = self._enviar_para_supervisao()
        mail.outbox.clear()

        resposta = self.client_supervisor.post(
            f'/api/processos/{processo.id}/revisar/',
            {
                'decisao': 'ajustes_solicitados',
                'parecer': 'Detalhar as etapas de conferência documental no fluxo.',
            },
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        processo.refresh_from_db()
        assert processo.status == StatusProcesso.AJUSTES_SOLICITADOS
        assert processo.aprovado_por is None
        assert processo.historico.filter(tipo='correcao').exists()

        assert Notificacao.objects.filter(
            destinatario=self.operacional, processo=processo,
            titulo='Correção solicitada no seu processo',
        ).exists()
        assert len(mail.outbox) == 1

        # O responsável volta a poder editar o mapeamento.
        edicao = self.client_operacional.patch(
            f'/api/processos/{processo.id}/',
            {'objetivo': 'Objetivo revisado após correção.'},
            format='json',
        )
        assert edicao.status_code == 200, edicao.data

    # ------------------------------------------------------------- coordenador
    @EMAIL_LOCMEM
    def test_coordenador_valida_processo_homologado(self):
        processo = self._enviar_para_supervisao()
        self.client_supervisor.post(
            f'/api/processos/{processo.id}/revisar/',
            {'decisao': 'aprovado', 'parecer': 'Ok.'},
            format='json',
        )
        mail.outbox.clear()

        resposta = self.client_coordenador.post(
            f'/api/processos/{processo.id}/publicar/',
            {'parecer': 'Validado conforme diretrizes.'},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        processo.refresh_from_db()
        assert processo.status == StatusProcesso.PUBLICADO
        assert processo.publicado_por_id == self.coordenador.id
        assert processo.publicado_em is not None
        assert processo.historico.filter(tipo='validacao').exists()

        destinatarios = set(
            Notificacao.objects.filter(processo=processo, titulo='Processo validado')
            .values_list('destinatario__email', flat=True)
        )
        assert {self.supervisor.email, self.operacional.email} <= destinatarios

    @EMAIL_LOCMEM
    def test_coordenador_solicita_ajustes_e_notifica_supervisor_e_responsavel(self):
        processo = self._enviar_para_supervisao()
        self.client_supervisor.post(
            f'/api/processos/{processo.id}/revisar/',
            {'decisao': 'aprovado', 'parecer': 'Ok.'},
            format='json',
        )
        mail.outbox.clear()

        resposta = self.client_coordenador.post(
            f'/api/processos/{processo.id}/devolver-supervisao/',
            {'parecer': 'Revisar os prazos legais das etapas finais.'},
            format='json',
        )

        assert resposta.status_code == 200, resposta.data
        processo.refresh_from_db()
        assert processo.status == StatusProcesso.AGUARDANDO_VALIDACAO
        assert processo.aprovado_por is None
        assert processo.historico.filter(tipo='correcao').exists()

        destinatarios = set(
            Notificacao.objects.filter(processo=processo)
            .values_list('destinatario__email', flat=True)
        )
        assert {self.supervisor.email, self.operacional.email} <= destinatarios
        assert len(mail.outbox) == 2

    # ------------------------------------------------------------- histórico/segurança
    def test_historico_registra_todo_o_percurso(self):
        processo = self._enviar_para_supervisao()

        resposta = self.client_supervisor.get(f'/api/processos/{processo.id}/historico/')

        assert resposta.status_code == 200
        tipos = [evento['tipo'] for evento in resposta.data]
        assert tipos[:3] == ['criacao', 'atribuicao', 'alteracao' if 'alteracao' in tipos else 'envio']

        for evento in resposta.data:
            assert evento['criado_em']
            assert evento['autor_nome']
            assert evento['tipo_label']

    def test_operacional_nao_homologa_processo(self):
        processo = self._enviar_para_supervisao()

        resposta = self.client_operacional.post(
            f'/api/processos/{processo.id}/revisar/',
            {'decisao': 'aprovado', 'parecer': 'Autoaprovação indevida.'},
            format='json',
        )

        assert resposta.status_code == 403

    # ------------------------------------------------------------- helpers
    def _criar_demanda(self) -> Processo:
        resposta = self.client_supervisor.post(
            '/api/processos/',
            {
                'nome': 'Análise de requerimento',
                'setor': SETOR,
                'objetivo': 'Mapear a análise de requerimentos.',
                'responsavel': str(self.operacional.id),
            },
            format='json',
        )
        assert resposta.status_code == 201, resposta.data
        return Processo.objects.get(pk=resposta.data['id'])

    def _enviar_para_supervisao(self) -> Processo:
        processo = self._criar_demanda()
        VersaoFluxoBPMN.objects.create(
            processo=processo,
            numero_versao='1.0',
            bpmn_xml='<bpmn:definitions />',
            gerado_por=self.operacional,
        )
        processo.status = StatusProcesso.EM_AVALIACAO
        processo.etapa_atual = 4
        processo.save(update_fields=['status', 'etapa_atual'])

        resposta = self.client_operacional.post(
            f'/api/processos/{processo.id}/submeter/',
            {
                'representa_processo': True,
                'nivel_edicao_necessario': 'nenhuma',
                'nota_precisao_geral': 5,
            },
            format='json',
        )
        assert resposta.status_code == 200, resposta.data
        return Processo.objects.get(pk=processo.pk)
