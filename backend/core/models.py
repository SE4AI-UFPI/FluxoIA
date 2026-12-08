import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class PapelUsuario(models.TextChoices):
    ADMIN = 'admin', 'Administrador'
    SUPERVISOR = 'supervisor', 'Supervisor de Setor'
    COORDENADOR = 'coordenador', 'Coordenador'
    OPERACIONAL = 'operacional', 'Usuário Operacional'


class UserManager(BaseUserManager):
    def create_user(self, email: str, nome: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError('O e-mail é obrigatório.')
        if not nome:
            raise ValueError('O nome é obrigatório.')

        email = self.normalize_email(email)
        extra_fields.setdefault('papel', PapelUsuario.OPERACIONAL)

        user = self.model(email=email, nome=nome.strip(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, nome: str, password: str | None = None, **extra_fields):
        extra_fields['papel'] = PapelUsuario.ADMIN
        extra_fields.setdefault('is_active', True)
        return self.create_user(email=email, nome=nome, password=password, **extra_fields)


class User(AbstractBaseUser):
    """
    Modelo de usuário do FluxoIA com dados funcionais e escopo RBAC.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField('e-mail', unique=True)
    nome = models.CharField('nome completo', max_length=150)
    papel = models.CharField(
        'papel no sistema',
        max_length=20,
        choices=PapelUsuario.choices,
        default=PapelUsuario.OPERACIONAL,
    )
    secretaria = models.CharField(
        'órgão ou secretaria',
        max_length=120,
        blank=True,
        default='',
        help_text='Ex.: SDU Leste, SECTI, SEMPLAN',
    )
    setor = models.CharField(
        'setor ou coordenação',
        max_length=120,
        blank=True,
        default='',
        help_text='Ex.: SDU: Protocolo, SDU: CEU - AAD',
    )
    cargo = models.CharField(
        'cargo ou função',
        max_length=120,
        blank=True,
        default='',
        help_text='Ex.: Analista, Coordenadora, Chefe de Divisão',
    )
    matricula = models.CharField(
        'matrícula funcional',
        max_length=50,
        blank=True,
        null=True,
        unique=True,
    )
    cpf = models.CharField('CPF', max_length=11, blank=True, null=True, unique=True)
    telefone = models.CharField('telefone', max_length=20, blank=True, default='')
    setores_vinculados = models.JSONField('setores vinculados', default=list, blank=True)
    permissoes = models.JSONField('permissões complementares', default=list, blank=True)

    is_active = models.BooleanField('ativo', default=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)
    ultimo_acesso = models.DateTimeField('último acesso', null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nome']

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'usuário'
        verbose_name_plural = 'usuários'
        ordering = ['nome']

    def __str__(self) -> str:
        return f'{self.nome} ({self.email})'


class StatusProcesso(models.TextChoices):
    RASCUNHO = 'rascunho', 'Rascunho'
    EM_ENTREVISTA = 'em_entrevista', 'Em Entrevista'
    EM_MODELAGEM = 'em_modelagem', 'Em Modelagem BPMN'
    EM_AVALIACAO = 'em_avaliacao', 'Em Avaliação'
    AGUARDANDO_VALIDACAO = 'aguardando_validacao', 'Aguardando Validação do Supervisor'
    AJUSTES_SOLICITADOS = 'ajustes_solicitados', 'Em Correção'
    APROVADO = 'aprovado', 'Homologado pelo Supervisor'
    PUBLICADO = 'publicado', 'Validado'
    EXCLUIDO = 'excluido', 'Excluído'


class PrioridadeDemanda(models.TextChoices):
    BAIXA = 'baixa', 'Baixa'
    MEDIA = 'media', 'Média'
    ALTA = 'alta', 'Alta'
    URGENTE = 'urgente', 'Urgente'


class Processo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codigo = models.CharField('código', max_length=40, unique=True, null=True, blank=True)
    nome = models.CharField('nome do processo', max_length=200)
    secretaria = models.CharField('secretaria / órgão', max_length=120, blank=True, default='')
    setor = models.CharField('setor / unidade', max_length=120)
    objetivo = models.TextField('objetivo do processo')
    descricao = models.TextField('descrição geral', blank=True, default='')
    legislacao = models.TextField('legislação ou norma relacionada', blank=True, default='')
    etapa_atual = models.PositiveSmallIntegerField('etapa atual', default=1)
    status = models.CharField(
        'status',
        max_length=30,
        choices=StatusProcesso.choices,
        default=StatusProcesso.RASCUNHO,
    )
    prioridade = models.CharField(
        'prioridade',
        max_length=10,
        choices=PrioridadeDemanda.choices,
        default=PrioridadeDemanda.MEDIA,
    )
    prazo = models.DateField('prazo de entrega', null=True, blank=True)
    versao_atual = models.CharField('versão atual', max_length=20, default='1.0')
    criado_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='processos_criados',
    )
    responsavel = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processos_atribuidos',
        help_text='Usuário operacional encarregado de executar o mapeamento.',
    )
    aprovado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processos_aprovados',
    )
    publicado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processos_publicados',
        help_text='Coordenador que deu o aval final e publicou o processo.',
    )
    submetido_em = models.DateTimeField('submetido em', null=True, blank=True)
    aprovado_em = models.DateTimeField('aprovado em', null=True, blank=True)
    publicado_em = models.DateTimeField('publicado em', null=True, blank=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        db_table = 'processos'
        verbose_name = 'processo'
        verbose_name_plural = 'processos'
        ordering = ['-atualizado_em']

    def __str__(self) -> str:
        return f'{self.codigo or "S/C"} - {self.nome}'


class ExclusaoProcesso(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.OneToOneField(
        Processo,
        on_delete=models.PROTECT,
        related_name='exclusao',
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exclusoes_processos',
    )
    usuario_nome = models.CharField('nome de quem excluiu', max_length=150)
    usuario_email = models.EmailField('e-mail de quem excluiu')
    numero_versao = models.CharField('versão no momento da exclusão', max_length=20)
    motivo = models.TextField('motivo da exclusão', blank=True, default='')
    criado_em = models.DateTimeField('excluído em', auto_now_add=True)

    class Meta:
        db_table = 'exclusoes_processos'
        verbose_name = 'exclusão de processo'
        verbose_name_plural = 'exclusões de processos'
        ordering = ['-criado_em']

    def __str__(self) -> str:
        return f'Exclusão - {self.processo.codigo or self.processo.nome}'


class EntrevistaProcesso(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.OneToOneField(
        Processo,
        on_delete=models.CASCADE,
        related_name='entrevista',
    )
    pergunta_atual_idx = models.PositiveSmallIntegerField('índice da pergunta atual', default=0)
    respostas = models.JSONField('respostas da entrevista', default=dict, blank=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        db_table = 'entrevistas_processo'
        verbose_name = 'entrevista do processo'
        verbose_name_plural = 'entrevistas de processos'

    def __str__(self) -> str:
        return f'Entrevista - {self.processo.nome}'


class OrigemVersaoBPMN(models.TextChoices):
    IA = 'ia', 'Geração IA'
    EDICAO_MANUAL = 'edicao_manual', 'Edição Manual'
    REGENERACAO_IA = 'regeneracao_ia', 'Regeneração IA'


class VersaoFluxoBPMN(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        Processo,
        on_delete=models.CASCADE,
        related_name='versoes_bpmn',
    )
    numero_versao = models.CharField('número da versão', max_length=20, default='1.0')
    bpmn_xml = models.TextField('XML BPMN 2.0')
    estrutura_json = models.JSONField(
        'estrutura intermediária e rastreabilidade',
        default=dict,
        blank=True,
    )
    origem = models.CharField(
        'origem',
        max_length=20,
        choices=OrigemVersaoBPMN.choices,
        default=OrigemVersaoBPMN.IA,
    )
    motivo_alteracao = models.CharField(
        'motivo da versão',
        max_length=255,
        default='Geração inicial do fluxo BPMN',
    )
    gerado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='versoes_bpmn_geradas',
    )
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'versoes_fluxo_bpmn'
        verbose_name = 'versão de fluxo BPMN'
        verbose_name_plural = 'versões de fluxo BPMN'
        ordering = ['criado_em']

    def __str__(self) -> str:
        return f'{self.processo.nome} - v{self.numero_versao}'


class NivelEdicaoFluxo(models.TextChoices):
    NENHUMA = 'nenhuma', 'Pronto de primeira, sem ajustes'
    PEQUENOS_AJUSTES = 'pequenos_ajustes', 'Apenas pequenos ajustes de nomes ou textos'
    AJUSTES_MODERADOS = 'ajustes_moderados', 'Precisou ajustar etapas, raias ou decisões'
    RECONSTRUCAO = 'reconstrucao', 'Precisou refazer grande parte do fluxo'


class FeedbackFluxoIA(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        Processo,
        on_delete=models.CASCADE,
        related_name='feedbacks_ia',
    )
    versao_bpmn = models.ForeignKey(
        VersaoFluxoBPMN,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedbacks',
    )
    autor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedbacks_ia_emitidos',
    )
    representa_processo = models.BooleanField('representa corretamente o processo')
    nota_precisao_geral = models.PositiveSmallIntegerField(
        'nota de precisão geral (1 a 5)',
        default=5,
    )
    nivel_edicao_necessario = models.CharField(
        'nível de edição necessário',
        max_length=30,
        choices=NivelEdicaoFluxo.choices,
        default=NivelEdicaoFluxo.NENHUMA,
    )
    clareza_entrevista = models.PositiveSmallIntegerField(
        'clareza da entrevista guiada (1 a 5)',
        default=5,
    )
    problemas_identificados = models.JSONField(
        'problemas identificados',
        default=list,
        blank=True,
    )
    observacoes = models.TextField('observações opcionais', blank=True, default='')
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'feedbacks_fluxo_ia'
        verbose_name = 'feedback de fluxo IA'
        verbose_name_plural = 'feedbacks de fluxo IA'
        ordering = ['-criado_em']

    def __str__(self) -> str:
        return f'Feedback IA - {self.processo.nome} ({self.nota_precisao_geral}/5)'


class DecisaoGovernanca(models.TextChoices):
    APROVADO = 'aprovado', 'Aprovado'
    AJUSTES_SOLICITADOS = 'ajustes_solicitados', 'Ajustes Solicitados'
    REJEITADO = 'rejeitado', 'Rejeitado'


class EtapaGovernanca(models.TextChoices):
    SUPERVISAO = 'supervisao', 'Homologação técnica (supervisor)'
    COORDENACAO = 'coordenacao', 'Aval final (coordenador)'


class RevisaoGovernanca(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        Processo,
        on_delete=models.CASCADE,
        related_name='revisoes_governanca',
    )
    versao_bpmn = models.ForeignKey(
        VersaoFluxoBPMN,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='revisoes',
    )
    revisor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='revisoes_realizadas',
    )
    etapa = models.CharField(
        'etapa da governança',
        max_length=20,
        choices=EtapaGovernanca.choices,
        default=EtapaGovernanca.SUPERVISAO,
    )
    decisao = models.CharField('decisão', max_length=25, choices=DecisaoGovernanca.choices)
    parecer = models.TextField('parecer do revisor', blank=True, default='')
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'revisoes_governanca'
        verbose_name = 'revisão de governança'
        verbose_name_plural = 'revisões de governança'
        ordering = ['-criado_em']

    def __str__(self) -> str:
        return f'Revisão ({self.decisao}) - {self.processo.nome}'


class PerguntaEntrevista(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chave = models.CharField('chave identificadora', max_length=50, unique=True)
    ordem = models.PositiveSmallIntegerField('ordem de exibição', default=1)
    titulo = models.CharField('título', max_length=120)
    enunciado = models.TextField('enunciado da pergunta')
    obrigatoria = models.BooleanField('obrigatória', default=False)
    ativa = models.BooleanField('ativa', default=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        db_table = 'perguntas_entrevista'
        verbose_name = 'pergunta da entrevista'
        verbose_name_plural = 'perguntas da entrevista'
        ordering = ['ordem']

    def __str__(self) -> str:
        return f'{self.ordem}. {self.titulo} ({self.chave})'


class LogValidacaoRespostaEntrevista(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs_validacao_entrevista',
    )
    processo = models.ForeignKey(
        Processo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs_validacao_entrevista',
    )
    processo_nome = models.CharField('nome do processo no momento', max_length=200, blank=True, default='')
    chave_pergunta = models.CharField('chave da pergunta', max_length=50)
    titulo_pergunta = models.CharField('título da pergunta', max_length=150)
    obrigatoria = models.BooleanField('pergunta obrigatória', default=False)
    resposta_enviada = models.TextField('resposta enviada pelo usuário', blank=True, default='')
    status = models.CharField('status da avaliação', max_length=20)
    origem = models.CharField('origem da avaliação', max_length=25, default='ia_llm')
    mensagem_feedback = models.TextField('feedback exibido', blank=True, default='')
    sugestao_melhoria = models.TextField('sugestão de melhoria', blank=True, default='')
    latencia_segundos = models.FloatField('latência da avaliação (s)', default=0.0)
    tokens_totais = models.PositiveIntegerField('tokens consumidos', default=0)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'logs_validacao_entrevista'
        verbose_name = 'log de validação de resposta da entrevista'
        verbose_name_plural = 'logs de validação de respostas da entrevista'
        ordering = ['criado_em']

    def __str__(self) -> str:
        return f'[{self.status}] {self.chave_pergunta} ({self.processo_nome or "Sem nome"})'


class TipoConvite(models.TextChoices):
    CONVITE = 'convite', 'Convite de cadastro'
    ATIVACAO = 'ativacao', 'Ativação de conta'


class StatusConvite(models.TextChoices):
    PENDENTE = 'pendente', 'Pendente'
    ACEITO = 'aceito', 'Aceito'
    EXPIRADO = 'expirado', 'Expirado'
    CANCELADO = 'cancelado', 'Cancelado'


class ConviteUsuario(models.Model):
    """
    Convite ou token de ativação enviado por e-mail ao servidor.

    - ``tipo=convite``: pré-cadastro. O servidor completa os próprios dados.
    - ``tipo=ativacao``: o administrador já criou a conta e o servidor apenas define a senha.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tipo = models.CharField(
        'tipo',
        max_length=20,
        choices=TipoConvite.choices,
        default=TipoConvite.CONVITE,
    )
    nome = models.CharField('nome', max_length=150)
    email = models.EmailField('e-mail institucional')
    secretaria = models.CharField('órgão ou secretaria', max_length=120, blank=True, default='')
    setor = models.CharField('setor ou unidade', max_length=120, blank=True, default='')
    cargo = models.CharField('cargo ou função', max_length=120, blank=True, default='')
    papel = models.CharField(
        'perfil de acesso',
        max_length=20,
        choices=PapelUsuario.choices,
        default=PapelUsuario.OPERACIONAL,
    )
    token = models.CharField('token seguro', max_length=64, unique=True)
    status = models.CharField(
        'status',
        max_length=20,
        choices=StatusConvite.choices,
        default=StatusConvite.PENDENTE,
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='convites_ativacao',
        verbose_name='usuário vinculado',
    )
    criado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='convites_criados',
        verbose_name='criado por',
    )
    criado_em = models.DateTimeField('data de envio', auto_now_add=True)
    expira_em = models.DateTimeField('data de expiração')
    reenviado_em = models.DateTimeField('último reenvio', null=True, blank=True)
    aceito_em = models.DateTimeField('aceito em', null=True, blank=True)

    class Meta:
        db_table = 'convites_usuario'
        verbose_name = 'convite de usuário'
        verbose_name_plural = 'convites de usuário'
        ordering = ['-criado_em']

    @property
    def expirado(self) -> bool:
        return self.expira_em <= timezone.now()

    @property
    def status_efetivo(self) -> str:
        if self.status == StatusConvite.PENDENTE and self.expirado:
            return StatusConvite.EXPIRADO
        return self.status

    def __str__(self) -> str:
        return f'{self.nome} <{self.email}> ({self.get_status_display()})'


class CategoriaEvento(models.TextChoices):
    AUTENTICACAO = 'autenticacao', 'Autenticação'
    USUARIOS = 'usuarios', 'Usuários'
    CONVITES = 'convites', 'Convites'
    GOVERNANCA = 'governanca', 'Governança'
    SISTEMA = 'sistema', 'Sistema'


class EventoAuditoria(models.Model):
    """Trilha de auditoria de acessos e ações administrativas."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    categoria = models.CharField('categoria', max_length=20, choices=CategoriaEvento.choices)
    acao = models.CharField('ação', max_length=60)
    descricao = models.CharField('descrição', max_length=255)
    ator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='eventos_auditoria',
        verbose_name='autor',
    )
    ator_email = models.CharField('e-mail do autor', max_length=254, blank=True, default='')
    alvo_email = models.CharField('e-mail do alvo', max_length=254, blank=True, default='')
    ip = models.GenericIPAddressField('endereço IP', null=True, blank=True)
    metadados = models.JSONField('metadados', default=dict, blank=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'eventos_auditoria'
        verbose_name = 'evento de auditoria'
        verbose_name_plural = 'eventos de auditoria'
        ordering = ['-criado_em']
        indexes = [
            models.Index(fields=['categoria', '-criado_em']),
            models.Index(fields=['-criado_em']),
        ]

    def __str__(self) -> str:
        return f'[{self.categoria}] {self.acao} — {self.descricao}'


class ConfiguracaoSistema(models.Model):
    """Configurações administrativas globais (registro único, pk=1)."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    nome_instituicao = models.CharField(
        'nome da instituição',
        max_length=150,
        default='FluxoIA — Governo do Estado do Piauí',
    )
    sigla_orgao = models.CharField('sigla do órgão', max_length=60, blank=True, default='')
    email_remetente = models.EmailField(
        'e-mail remetente',
        default='nao-responda@fluxoia.pi.gov.br',
    )
    dominio_institucional = models.CharField(
        'domínio institucional',
        max_length=120,
        blank=True,
        default='pi.gov.br',
        help_text='Ex.: pi.gov.br',
    )
    exigir_email_institucional = models.BooleanField(
        'exigir e-mail institucional',
        default=True,
    )
    permitir_autocadastro = models.BooleanField('permitir autocadastro', default=True)
    notificacoes_email = models.BooleanField('enviar notificações por e-mail', default=True)
    dias_expiracao_convite = models.PositiveSmallIntegerField(
        'validade do convite (dias)',
        default=7,
    )
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)
    atualizado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='configuracoes_atualizadas',
        verbose_name='atualizado por',
    )

    class Meta:
        db_table = 'configuracoes_sistema'
        verbose_name = 'configuração do sistema'
        verbose_name_plural = 'configurações do sistema'

    @classmethod
    def carregar(cls) -> 'ConfiguracaoSistema':
        configuracao, _ = cls.objects.get_or_create(pk=1)
        return configuracao

    def save(self, *args, **kwargs):
        self.id = 1
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.nome_instituicao


class TipoEventoProcesso(models.TextChoices):
    CRIACAO = 'criacao', 'Criação da demanda'
    ATRIBUICAO = 'atribuicao', 'Responsável atribuído'
    ALTERACAO = 'alteracao', 'Alteração realizada'
    ENVIO = 'envio', 'Enviado para supervisão'
    CORRECAO = 'correcao', 'Correção solicitada'
    HOMOLOGACAO = 'homologacao', 'Homologação do supervisor'
    VALIDACAO = 'validacao', 'Validação do coordenador'
    EXCLUSAO = 'exclusao', 'Exclusão'


class HistoricoProcesso(models.Model):
    """Registro imutável de cada evento do fluxo hierárquico de aprovação."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(
        Processo,
        on_delete=models.CASCADE,
        related_name='historico',
    )
    tipo = models.CharField('tipo', max_length=20, choices=TipoEventoProcesso.choices)
    descricao = models.TextField('descrição')
    autor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='eventos_processo',
        verbose_name='autor da ação',
    )
    autor_nome = models.CharField('nome do autor', max_length=150, blank=True, default='')
    autor_papel = models.CharField('perfil do autor', max_length=20, blank=True, default='')
    metadados = models.JSONField('metadados', default=dict, blank=True)
    criado_em = models.DateTimeField('registrado em', auto_now_add=True)

    class Meta:
        db_table = 'historico_processos'
        verbose_name = 'evento do histórico do processo'
        verbose_name_plural = 'eventos do histórico do processo'
        ordering = ['criado_em']
        indexes = [models.Index(fields=['processo', 'criado_em'])]

    def __str__(self) -> str:
        return f'{self.get_tipo_display()} — {self.processo_id}'


class CategoriaNotificacao(models.TextChoices):
    FLUXO = 'fluxo', 'Fluxo de aprovação'
    CONVITE = 'convite', 'Convite'
    SISTEMA = 'sistema', 'Sistema'


class Notificacao(models.Model):
    """Caixa de entrada interna do usuário, espelhada por e-mail quando habilitado."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    destinatario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notificacoes',
    )
    categoria = models.CharField(
        'categoria',
        max_length=20,
        choices=CategoriaNotificacao.choices,
        default=CategoriaNotificacao.FLUXO,
    )
    titulo = models.CharField('título', max_length=150)
    mensagem = models.TextField('mensagem')
    processo = models.ForeignKey(
        Processo,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notificacoes',
    )
    lida = models.BooleanField('lida', default=False)
    criado_em = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        db_table = 'notificacoes'
        verbose_name = 'notificação'
        verbose_name_plural = 'notificações'
        ordering = ['-criado_em']
        indexes = [models.Index(fields=['destinatario', 'lida', '-criado_em'])]

    def __str__(self) -> str:
        return f'{self.titulo} → {self.destinatario_id}'


# ---------------------------------------------------------------------------
# Orientações — assistente público de apoio operacional
# ---------------------------------------------------------------------------


class SinonimoOrientacao(models.Model):
    """
    Equivalências de vocabulário usadas na identificação do processo.

    Ex.: ``termo="interdição de via"`` com ``sinonimos=["bloqueio de rua", "fechar rua"]``.
    Editável pelo Django admin; nenhum ajuste de código é necessário para incluir
    gírias ou nomes populares usados pelos solicitantes.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    termo = models.CharField(
        'termo de referência',
        max_length=80,
        unique=True,
        help_text='Forma preferencial, em minúsculas. Ex.: interdição de via',
    )
    sinonimos = models.JSONField(
        'sinônimos',
        default=list,
        blank=True,
        help_text='Lista de expressões equivalentes. Ex.: ["bloqueio de rua", "fechar rua"]',
    )
    observacao = models.CharField('observação', max_length=255, blank=True, default='')
    ativo = models.BooleanField('ativo', default=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        db_table = 'orientacoes_sinonimos'
        verbose_name = 'sinônimo de orientação'
        verbose_name_plural = 'sinônimos de orientação'
        ordering = ['termo']

    def __str__(self) -> str:
        return f'{self.termo} ({len(self.sinonimos or [])} sinônimos)'

    @classmethod
    def mapa(cls) -> dict[str, frozenset[str]]:
        """Mapa ``variação -> grupo de variações`` expandido nos dois sentidos."""
        from .services.orientacoes.normalizacao import normalizar

        mapa: dict[str, frozenset[str]] = {}
        if not cls.objects.filter(ativo=True).exists():
            return mapa

        for registro in cls.objects.filter(ativo=True):
            variacoes = {normalizar(registro.termo)}
            variacoes.update(normalizar(item) for item in (registro.sinonimos or []))
            variacoes.discard('')
            grupo = frozenset(variacoes)
            for variacao in grupo:
                mapa[variacao] = grupo
        return mapa


class IndiceOrientacao(models.Model):
    """
    Índice de leitura do corpus oficial (somente processos já validados).

    Guarda um snapshot de ``estrutura_json`` para que a resposta pública nunca
    dependa de rascunhos: se o processo voltar para modelagem, o snapshot da
    versão publicada continua servindo de fonte até nova publicação.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.OneToOneField(
        Processo,
        on_delete=models.CASCADE,
        related_name='indice_orientacao',
    )
    versao = models.ForeignKey(
        VersaoFluxoBPMN,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='indices_orientacao',
        verbose_name='versão publicada indexada',
    )
    versao_numero = models.CharField('número da versão indexada', max_length=20, blank=True, default='')
    em_revisao = models.BooleanField(
        'em revisão',
        default=False,
        help_text='Há uma versão nova em andamento; a resposta continua usando a publicada.',
    )
    texto_indexado = models.TextField('texto indexado', blank=True, default='')
    texto_busca = models.TextField(
        'texto normalizado para busca textual',
        blank=True,
        default='',
        help_text=(
            'Cópia sem acentos e em minúsculas de texto_indexado. Precisa ser '
            'normalizada igual aos termos da consulta para que o stemmer do '
            'PostgreSQL produza os mesmos lexemas.'
        ),
    )
    termos = models.JSONField('termos normalizados', default=list, blank=True)
    estrutura = models.JSONField('snapshot da estrutura publicada', default=dict, blank=True)
    indexado_em = models.DateTimeField('indexado em', auto_now=True)

    class Meta:
        db_table = 'orientacoes_indice'
        verbose_name = 'índice de orientação'
        verbose_name_plural = 'índice de orientações'
        ordering = ['processo__nome']
        indexes = [models.Index(fields=['em_revisao'])]

    def __str__(self) -> str:
        return f'Índice — {self.processo.nome} (v{self.versao_numero or "?"})'


class StatusConsultaOrientacao(models.TextChoices):
    RESPONDIDA = 'respondida', 'Respondida'
    ESCLARECIMENTO = 'esclarecimento', 'Aguardando esclarecimento'
    NAO_ENCONTRADA = 'nao_encontrada', 'Não encontrada na base oficial'
    ERRO = 'erro', 'Falha no processamento'


class OrientacaoConsulta(models.Model):
    """
    Consulta anônima ao assistente público.

    Nenhum dado pessoal é persistido: ``texto_consulta`` já chega mascarado e o
    IP é guardado apenas como hash (para auditoria de abuso, sem identificar a
    pessoa). A retenção é controlada por ``ORIENTACOES_RETENCAO_DIAS``.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sessao_id = models.CharField('identificador da sessão', max_length=64, db_index=True)
    ip_hash = models.CharField('hash do IP', max_length=64, blank=True, default='')
    texto_consulta = models.TextField('consulta (mascarada)')
    status = models.CharField(
        'status',
        max_length=20,
        choices=StatusConsultaOrientacao.choices,
        default=StatusConsultaOrientacao.RESPONDIDA,
    )
    processo = models.ForeignKey(
        Processo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consultas_orientacao',
    )
    versao_numero = models.CharField('versão usada na resposta', max_length=20, blank=True, default='')
    confianca = models.FloatField('confiança da identificação', default=0.0)
    total_mensagens = models.PositiveIntegerField('total de mensagens', default=0)
    criado_em = models.DateTimeField('criada em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizada em', auto_now=True)

    class Meta:
        db_table = 'orientacoes_consultas'
        verbose_name = 'consulta de orientação'
        verbose_name_plural = 'consultas de orientação'
        ordering = ['-criado_em']
        indexes = [
            models.Index(fields=['sessao_id', '-criado_em']),
            models.Index(fields=['-criado_em']),
        ]

    def __str__(self) -> str:
        return f'Consulta {self.id} ({self.get_status_display()})'


class PapelMensagemOrientacao(models.TextChoices):
    USUARIO = 'usuario', 'Usuário'
    ASSISTENTE = 'assistente', 'Assistente'


class OrientacaoMensagem(models.Model):
    """Turno da conversa, com as fontes e evidências usadas na resposta."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    consulta = models.ForeignKey(
        OrientacaoConsulta,
        on_delete=models.CASCADE,
        related_name='mensagens',
    )
    papel = models.CharField('papel', max_length=20, choices=PapelMensagemOrientacao.choices)
    conteudo = models.TextField('conteúdo')
    fontes = models.JSONField('fontes oficiais', default=list, blank=True)
    evidencias = models.JSONField('evidências utilizadas', default=dict, blank=True)
    opcoes = models.JSONField('opções de esclarecimento', default=list, blank=True)
    criado_em = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        db_table = 'orientacoes_mensagens'
        verbose_name = 'mensagem de orientação'
        verbose_name_plural = 'mensagens de orientação'
        ordering = ['criado_em']
        indexes = [models.Index(fields=['consulta', 'criado_em'])]

    def __str__(self) -> str:
        return f'{self.get_papel_display()} — {self.consulta_id}'


class OrientacaoFeedback(models.Model):
    """Avaliação de utilidade da resposta (uma por consulta)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    consulta = models.OneToOneField(
        OrientacaoConsulta,
        on_delete=models.CASCADE,
        related_name='feedback',
    )
    util = models.BooleanField('resposta útil')
    motivo = models.CharField('motivo', max_length=255, blank=True, default='')
    criado_em = models.DateTimeField('criado em', auto_now_add=True)

    class Meta:
        db_table = 'orientacoes_feedback'
        verbose_name = 'feedback de orientação'
        verbose_name_plural = 'feedbacks de orientação'
        ordering = ['-criado_em']

    def __str__(self) -> str:
        return f'Feedback {"útil" if self.util else "não útil"} — {self.consulta_id}'


class OrientacaoNaoEncontrada(models.Model):
    """
    Demanda não coberta pelo corpus oficial.

    Serve como fila de lacunas para a gestão (fora do escopo desta entrega):
    registra o termo mascarado e quantas vezes ele apareceu.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    consulta = models.ForeignKey(
        OrientacaoConsulta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='nao_encontradas',
    )
    termo = models.CharField('termo consultado (mascarado)', max_length=200)
    termo_normalizado = models.CharField('termo normalizado', max_length=200, unique=True)
    ocorrencias = models.PositiveIntegerField('ocorrências', default=1)
    resolvido_em = models.DateTimeField('resolvido em', null=True, blank=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        db_table = 'orientacoes_nao_encontradas'
        verbose_name = 'demanda não encontrada'
        verbose_name_plural = 'demandas não encontradas'
        ordering = ['-atualizado_em']

    def __str__(self) -> str:
        return f'{self.termo} ({self.ocorrencias}x)'





