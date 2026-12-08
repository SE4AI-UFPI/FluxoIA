import pytest
from django.core import mail
from django.test import override_settings
from rest_framework.test import APIClient

from core.models import (
    CategoriaEvento,
    ConfiguracaoSistema,
    ConviteUsuario,
    EventoAuditoria,
    PapelUsuario,
    StatusConvite,
    TipoConvite,
    User,
)

LOCMEM_EMAIL = override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    FRONTEND_BASE_URL='http://localhost:5173',
)


@pytest.mark.django_db
class TestPainelAdministrativo:
    def setup_method(self):
        self.client = APIClient()
        # Domínio institucional desativado para permitir e-mails de teste.
        ConfiguracaoSistema.objects.update_or_create(
            pk=1,
            defaults={
                'exigir_email_institucional': False,
                'dominio_institucional': 'pi.gov.br',
            },
        )
        self.admin = User.objects.create_superuser(
            email='admin-painel@example.test',
            nome='Admin Painel',
            password='AdminPassword@123',
        )
        login = self.client.post(
            '/api/auth/login/',
            {'email': self.admin.email, 'password': 'AdminPassword@123'},
            format='json',
        )
        assert login.status_code == 200, login.data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def _criar_usuario(self, email: str, **kwargs):
        return User.objects.create_user(
            email=email,
            nome=kwargs.pop('nome', 'Servidor Teste'),
            password='Password@123',
            setor=kwargs.pop('setor', 'SDU: Protocolo'),
            secretaria=kwargs.pop('secretaria', 'SDU - Desenvolvimento Urbano'),
            **kwargs,
        )

    # ---------------------------------------------------------------- resumo/perfis
    def test_resumo_administrativo_conta_usuarios_convites_e_perfis(self):
        self._criar_usuario('ativo1@example.test')
        inativo = self._criar_usuario('inativo1@example.test')
        inativo.is_active = False
        inativo.save(update_fields=['is_active'])
        ConviteUsuario.objects.create(
            nome='Pendente',
            email='pendente@example.test',
            setor='SDU: Protocolo',
            token='token-pendente',
            expira_em='2999-01-01T00:00:00Z',
        )

        res = self.client.get('/api/admin/resumo/')

        assert res.status_code == 200
        assert res.data['usuarios_ativos'] == 2  # admin + ativo1
        assert res.data['usuarios_inativos'] == 1
        assert res.data['convites_pendentes'] == 1
        assert res.data['perfis_acesso'] >= 1

    def test_perfis_e_setores_expoem_catalogo_do_rbac(self):
        self._criar_usuario('setor1@example.test', setor='SDU: Licenciamento')

        perfis = self.client.get('/api/admin/perfis/')
        assert perfis.status_code == 200
        valores = {perfil['valor'] for perfil in perfis.data}
        assert {PapelUsuario.ADMIN, PapelUsuario.SUPERVISOR,
                PapelUsuario.COORDENADOR, PapelUsuario.OPERACIONAL} <= valores
        assert all(perfil['permissoes'] for perfil in perfis.data)

        setores = self.client.get('/api/admin/setores/')
        assert setores.status_code == 200
        assert any(linha['setor'] == 'SDU: Licenciamento' for linha in setores.data)

    # ---------------------------------------------------------------- convites
    @LOCMEM_EMAIL
    def test_criar_convite_gera_token_link_expiracao_e_email(self):
        res = self.client.post(
            '/api/convites/',
            {
                'nome': 'Maria Convidada',
                'email': 'maria.convidada@example.test',
                'secretaria': 'SDU - Desenvolvimento Urbano',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
            },
            format='json',
        )

        assert res.status_code == 201, res.data
        assert res.data['status'] == StatusConvite.PENDENTE
        assert res.data['link_ativacao'].startswith('http://localhost:5173/ativar-conta?token=')
        assert res.data['expira_em']
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ['maria.convidada@example.test']
        assert 'ativar-conta?token=' in mail.outbox[0].body

        convite = ConviteUsuario.objects.get(email='maria.convidada@example.test')
        assert convite.tipo == TipoConvite.CONVITE
        assert convite.token in res.data['link_ativacao']
        assert EventoAuditoria.objects.filter(acao='convite_criado').exists()

    @LOCMEM_EMAIL
    def test_convite_recusa_email_ja_cadastrado(self):
        self._criar_usuario('existente@example.test')

        res = self.client.post(
            '/api/convites/',
            {
                'nome': 'Já Existe',
                'email': 'existente@example.test',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
            },
            format='json',
        )

        assert res.status_code == 400
        assert 'email' in res.data

    @LOCMEM_EMAIL
    def test_reenviar_e_cancelar_convite(self):
        criar = self.client.post(
            '/api/convites/',
            {
                'nome': 'João Convidado',
                'email': 'joao.convidado@example.test',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
            },
            format='json',
        )
        convite_id = criar.data['id']
        token_anterior = ConviteUsuario.objects.get(id=convite_id).token

        reenvio = self.client.post(f'/api/convites/{convite_id}/reenviar/')
        assert reenvio.status_code == 200, reenvio.data
        convite = ConviteUsuario.objects.get(id=convite_id)
        assert convite.token != token_anterior
        assert convite.reenviado_em is not None
        assert len(mail.outbox) == 2

        cancelamento = self.client.post(f'/api/convites/{convite_id}/cancelar/')
        assert cancelamento.status_code == 200
        convite.refresh_from_db()
        assert convite.status == StatusConvite.CANCELADO

    @LOCMEM_EMAIL
    def test_aceitar_convite_cria_usuario_e_permite_login(self):
        criar = self.client.post(
            '/api/convites/',
            {
                'nome': 'Ana Convidada',
                'email': 'ana.convidada@example.test',
                'secretaria': 'SDU - Desenvolvimento Urbano',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
            },
            format='json',
        )
        token = ConviteUsuario.objects.get(id=criar.data['id']).token

        publico = APIClient().get(f'/api/convites/publico/{token}/')
        assert publico.status_code == 200
        assert publico.data['nome'] == 'Ana Convidada'

        aceite = APIClient().post(
            '/api/convites/aceitar/',
            {
                'token': token,
                'password': 'SenhaForte@123',
                'cpf': '529.982.247-25',
                'matricula': 'MAT-9001',
            },
            format='json',
        )
        assert aceite.status_code == 201, aceite.data
        assert aceite.data['user']['email'] == 'ana.convidada@example.test'
        assert 'access' in aceite.data

        convite = ConviteUsuario.objects.get(id=criar.data['id'])
        assert convite.status == StatusConvite.ACEITO
        assert convite.aceito_em is not None

        login = APIClient().post(
            '/api/auth/login/',
            {'email': 'ana.convidada@example.test', 'password': 'SenhaForte@123'},
            format='json',
        )
        assert login.status_code == 200

    def test_convite_expirado_nao_pode_ser_aceito(self):
        convite = ConviteUsuario.objects.create(
            nome='Expirado',
            email='expirado@example.test',
            setor='SDU: Protocolo',
            token='token-expirado',
            expira_em='2000-01-01T00:00:00Z',
        )

        res = APIClient().post(
            '/api/convites/aceitar/',
            {'token': convite.token, 'password': 'SenhaForte@123'},
            format='json',
        )
        assert res.status_code == 400

    # ---------------------------------------------------------------- fluxo A
    @LOCMEM_EMAIL
    def test_cadastro_direto_sem_senha_gera_email_de_ativacao(self):
        res = self.client.post(
            '/api/usuarios/',
            {
                'nome': 'Pedro Direto',
                'email': 'pedro.direto@example.test',
                'cpf': '529.982.247-25',
                'matricula': 'MAT-7001',
                'cargo': 'Analista',
                'secretaria': 'SDU - Desenvolvimento Urbano',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
                'is_active': True,
            },
            format='json',
        )

        assert res.status_code == 201, res.data
        usuario = User.objects.get(email='pedro.direto@example.test')
        assert usuario.has_usable_password() is False

        convite = ConviteUsuario.objects.get(usuario=usuario)
        assert convite.tipo == TipoConvite.ATIVACAO
        assert len(mail.outbox) == 1
        assert 'ativar-conta?token=' in mail.outbox[0].body

        ativacao = APIClient().post(
            '/api/convites/aceitar/',
            {'token': convite.token, 'password': 'NovaSenha@123'},
            format='json',
        )
        assert ativacao.status_code == 201, ativacao.data
        usuario.refresh_from_db()
        assert usuario.check_password('NovaSenha@123')

    # ---------------------------------------------------------------- auditoria/config
    def test_auditoria_registra_login_e_mudancas_de_usuario(self):
        criado = self.client.post(
            '/api/usuarios/',
            {
                'nome': 'Auditado',
                'email': 'auditado@example.test',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
                'password': 'Password@123',
            },
            format='json',
        )
        assert criado.status_code == 201, criado.data

        eventos = self.client.get('/api/admin/auditoria/?categoria=usuarios')
        assert eventos.status_code == 200
        assert any(item['acao'] == 'usuario_criado' for item in eventos.data)

        todos = self.client.get('/api/admin/auditoria/')
        assert todos.status_code == 200
        acoes = {item['acao'] for item in todos.data}
        assert 'login' in acoes

        alimentado = self.client.get('/api/admin/auditoria/?q=auditado@example.test')
        assert alimentado.status_code == 200
        assert any('auditado@example.test' in item['alvo_email'] for item in alimentado.data)

    def test_configuracoes_sao_lidas_e_atualizadas(self):
        res = self.client.get('/api/admin/configuracoes/')
        assert res.status_code == 200
        assert res.data['dias_expiracao_convite'] >= 1

        patch = self.client.patch(
            '/api/admin/configuracoes/',
            {'dias_expiracao_convite': 15, 'dominio_institucional': 'pi.gov.br'},
            format='json',
        )
        assert patch.status_code == 200, patch.data
        assert patch.data['dias_expiracao_convite'] == 15
        assert ConfiguracaoSistema.carregar().dias_expiracao_convite == 15
        assert EventoAuditoria.objects.filter(
            categoria=CategoriaEvento.SISTEMA, acao='configuracao_atualizada',
        ).exists()

    def test_validacao_de_expiracao_do_convite(self):
        res = self.client.patch(
            '/api/admin/configuracoes/',
            {'dias_expiracao_convite': 500},
            format='json',
        )
        assert res.status_code == 400

    @LOCMEM_EMAIL
    def test_dominio_institucional_bloqueia_convite_externo(self):
        configuracao = ConfiguracaoSistema.carregar()
        configuracao.exigir_email_institucional = True
        configuracao.dominio_institucional = 'pi.gov.br'
        configuracao.save()

        res = self.client.post(
            '/api/convites/',
            {
                'nome': 'Externo',
                'email': 'externo@gmail.com',
                'setor': 'SDU: Protocolo',
                'papel': PapelUsuario.OPERACIONAL,
            },
            format='json',
        )
        assert res.status_code == 400
        assert 'email' in res.data

    def test_perfil_nao_admin_nao_acessa_painel(self):
        user = self._criar_usuario('operador@example.test')
        client = APIClient()
        login = client.post(
            '/api/auth/login/',
            {'email': user.email, 'password': 'Password@123'},
            format='json',
        )
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        assert client.get('/api/admin/resumo/').status_code == 403
        assert client.get('/api/admin/auditoria/').status_code == 403
        assert client.get('/api/convites/').status_code == 403
