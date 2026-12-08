from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
import re
from .models import (
    ConfiguracaoSistema,
    ConviteUsuario,
    DecisaoGovernanca,
    EntrevistaProcesso,
    EventoAuditoria,
    ExclusaoProcesso,
    FeedbackFluxoIA,
    HistoricoProcesso,
    NivelEdicaoFluxo,
    Notificacao,
    OrigemVersaoBPMN,
    PapelUsuario,
    PerguntaEntrevista,
    PrioridadeDemanda,
    Processo,
    RevisaoGovernanca,
    SinonimoOrientacao,
    StatusConvite,
    StatusProcesso,
    TipoConvite,
    User,
    VersaoFluxoBPMN,
)


class UserSerializer(serializers.ModelSerializer):
    """DTO de leitura e validação de usuários."""

    PERMISSOES_POR_PAPEL = {
        PapelUsuario.SUPERVISOR: {
            'visualizar_relatorios', 'exportar_dados', 'aprovar_fluxos',
            'assinar_documentos', 'gerenciar_indicadores', 'homologar_processos',
            'gerar_editar_diagramas_institucionais', 'exportar_artefatos',
            'acessar_dashboard',
        },
        PapelUsuario.COORDENADOR: {
            'exportar_dados', 'gerenciar_indicadores', 'acessar_dashboard',
            'distribuir_tarefas', 'gerenciar_equipes', 'consultar_processos',
            'responder_entrevistas_guiadas', 'gerar_editar_diagramas_institucionais',
            'exportar_artefatos', 'publicar_processos',
        },
        PapelUsuario.OPERACIONAL: {
            'executar_atividades', 'atualizar_informacoes', 'consultar_processos',
            'responder_entrevistas_guiadas', 'acessar_dashboard',
        },
    }
    permissoes = serializers.ListField(
        child=serializers.CharField(max_length=40), required=False,
    )
    setores_vinculados = serializers.ListField(
        child=serializers.CharField(max_length=120), required=False,
    )
    cpf = serializers.CharField(required=False, allow_blank=True, max_length=14)

    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        style={'input_type': 'password'},
    )

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'nome',
            'papel',
            'secretaria',
            'setor',
            'cargo',
            'matricula',
            'cpf',
            'telefone',
            'setores_vinculados',
            'permissoes',
            'is_active',
            'criado_em',
            'atualizado_em',
            'ultimo_acesso',
            'password',
        ]
        read_only_fields = ['id', 'criado_em', 'atualizado_em', 'ultimo_acesso']

    def validate_matricula(self, value):
        return None if value == '' else value

    def validate_cpf(self, value):
        if not value:
            return None

        if not re.fullmatch(r'(\d{11}|\d{3}\.\d{3}\.\d{3}-\d{2})', value):
            raise serializers.ValidationError('Informe um CPF válido.')

        digits = ''.join(character for character in value if character.isdigit())
        if len(digits) != 11 or len(set(digits)) == 1:
            raise serializers.ValidationError('Informe um CPF válido.')

        for length in (9, 10):
            total = sum(int(digit) * weight for digit, weight in zip(digits[:length], range(length + 1, 1, -1)))
            check_digit = (total * 10) % 11
            if check_digit == 10:
                check_digit = 0
            if check_digit != int(digits[length]):
                raise serializers.ValidationError('Informe um CPF válido.')

        return digits

    def validate_password(self, value):
        if value:
            validate_password(value)
        return value

    def validate(self, attrs):
        # A senha é opcional na criação: quando ausente, o usuário é criado com
        # senha inutilizável e recebe por e-mail um link de ativação.
        request = self.context.get('request')
        if (
            self.instance is not None
            and request is not None
            and getattr(request, 'user', None) is not None
            and request.user.is_authenticated
            and request.user.papel != PapelUsuario.ADMIN
        ):
            for campo_restrito in (
                'papel',
                'is_active',
                'secretaria',
                'setor',
                'setores_vinculados',
                'permissoes',
            ):
                attrs.pop(campo_restrito, None)

        papel = attrs.get('papel', self.instance.papel if self.instance else PapelUsuario.OPERACIONAL)
        setor = attrs.get('setor', self.instance.setor if self.instance else '')
        setores_vinculados = attrs.get(
            'setores_vinculados', self.instance.setores_vinculados if self.instance else [],
        )

        if papel in (PapelUsuario.SUPERVISOR, PapelUsuario.COORDENADOR, PapelUsuario.OPERACIONAL) and not setor.strip():
            raise serializers.ValidationError({'setor': 'Informe o setor de atuação deste perfil.'})

        permissoes = attrs.get('permissoes', self.instance.permissoes if self.instance else [])
        permissoes_permitidas = self.PERMISSOES_POR_PAPEL.get(papel)
        if permissoes_permitidas is not None and not set(permissoes).issubset(permissoes_permitidas):
            raise serializers.ValidationError({'permissoes': 'Há permissões incompatíveis com o perfil selecionado.'})

        if papel == PapelUsuario.ADMIN:
            if setores_vinculados:
                raise serializers.ValidationError({'setores_vinculados': 'Administradores possuem escopo institucional completo.'})
            if attrs.get('permissoes'):
                raise serializers.ValidationError({'permissoes': 'Administradores possuem acesso total.'})

        return attrs


class RegisterSerializer(serializers.ModelSerializer):
    """DTO para validação do auto-cadastro (Sign Up)."""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'},
    )
    papel = serializers.ChoiceField(
        choices=[
            (PapelUsuario.OPERACIONAL, 'Usuário Operacional'),
        ],
        default=PapelUsuario.OPERACIONAL,
        required=False,
    )

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'nome',
            'password',
            'papel',
            'secretaria',
            'setor',
            'cargo',
            'matricula',
        ]
        read_only_fields = ['id']

    def validate_matricula(self, value):
        return None if value == '' else value


class ChangePasswordSerializer(serializers.Serializer):
    senha_atual = serializers.CharField(write_only=True, required=True)
    nova_senha = serializers.CharField(write_only=True, required=True, validators=[validate_password])

    def validate_senha_atual(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('A senha atual está incorreta.')
        return value


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['nome'] = user.nome
        token['papel'] = user.papel
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class EntrevistaProcessoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EntrevistaProcesso
        fields = [
            'id',
            'pergunta_atual_idx',
            'respostas',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'atualizado_em']

    def validate_respostas(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('As respostas da entrevista devem ser um objeto JSON.')
        return value


class VersaoFluxoBPMNSerializer(serializers.ModelSerializer):
    gerado_por_nome = serializers.CharField(source='gerado_por.nome', read_only=True, default='')

    class Meta:
        model = VersaoFluxoBPMN
        fields = [
            'id',
            'numero_versao',
            'bpmn_xml',
            'estrutura_json',
            'origem',
            'motivo_alteracao',
            'gerado_por',
            'gerado_por_nome',
            'criado_em',
        ]
        read_only_fields = ['id', 'gerado_por', 'gerado_por_nome', 'criado_em']


class AjusteLayoutBPMNSerializer(serializers.Serializer):
    """Ajuste exclusivamente visual do BPMN (layout/coordenadas), sem nova versão funcional."""

    bpmn_xml = serializers.CharField()
    motivo_alteracao = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        default='Ajuste visual de layout (sem alteração funcional)',
    )

    def validate_bpmn_xml(self, value: str) -> str:
        if '<' not in value or 'definitions' not in value:
            raise serializers.ValidationError('XML BPMN inválido.')
        return value


class FeedbackFluxoIASerializer(serializers.ModelSerializer):
    PROBLEMAS_VALIDOS = {
        'etapas_ausentes',        'raias_incorretas',
        'decisoes_incorretas',
        'sequencia_incorreta',
        'aprovacoes_ausentes',
    }
    autor_nome = serializers.CharField(source='autor.nome', read_only=True, default='')
    nota_precisao_geral = serializers.IntegerField(min_value=1, max_value=5, default=5)
    clareza_entrevista = serializers.IntegerField(min_value=1, max_value=5, default=5)
    problemas_identificados = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list,
    )

    class Meta:
        model = FeedbackFluxoIA
        fields = [
            'id',
            'versao_bpmn',
            'autor',
            'autor_nome',
            'representa_processo',
            'nota_precisao_geral',
            'nivel_edicao_necessario',
            'clareza_entrevista',
            'problemas_identificados',
            'observacoes',
            'criado_em',
        ]
        read_only_fields = ['id', 'autor', 'autor_nome', 'criado_em']

    def validate_problemas_identificados(self, value):
        invalidos = set(value) - self.PROBLEMAS_VALIDOS
        if invalidos:
            raise serializers.ValidationError(
                f'Problemas inválidos: {", ".join(sorted(invalidos))}.'
            )
        return value


class RevisaoGovernancaSerializer(serializers.ModelSerializer):
    revisor_nome = serializers.CharField(source='revisor.nome', read_only=True, default='')

    class Meta:
        model = RevisaoGovernanca
        fields = [
            'id',
            'versao_bpmn',
            'revisor',
            'revisor_nome',
            'etapa',
            'decisao',
            'parecer',
            'criado_em',
        ]
        read_only_fields = ['id', 'revisor', 'revisor_nome', 'etapa', 'criado_em']


class ExclusaoProcessoSerializer(serializers.ModelSerializer):
    processo_codigo = serializers.CharField(source='processo.codigo', read_only=True, default='')

    class Meta:
        model = ExclusaoProcesso
        fields = [
            'id',
            'processo',
            'processo_codigo',
            'usuario',
            'usuario_nome',
            'usuario_email',
            'numero_versao',
            'motivo',
            'criado_em',
        ]
        read_only_fields = fields


class ProcessoSerializer(serializers.ModelSerializer):
    criado_por_nome = serializers.CharField(source='criado_por.nome', read_only=True, default='')
    prioridade_label = serializers.CharField(source='get_prioridade_display', read_only=True)
    responsavel = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )
    responsavel_nome = serializers.CharField(source='responsavel.nome', read_only=True, default='')
    aprovado_por_nome = serializers.CharField(source='aprovado_por.nome', read_only=True, default='')
    publicado_por_nome = serializers.CharField(source='publicado_por.nome', read_only=True, default='')
    bpmn_xml_atual = serializers.SerializerMethodField()
    entrevista = EntrevistaProcessoSerializer(required=False)
    versoes_bpmn = VersaoFluxoBPMNSerializer(many=True, read_only=True)
    feedbacks_ia = FeedbackFluxoIASerializer(many=True, read_only=True)
    revisoes_governanca = RevisaoGovernancaSerializer(many=True, read_only=True)
    exclusao = ExclusaoProcessoSerializer(read_only=True, allow_null=True, default=None)

    class Meta:
        model = Processo
        fields = [
            'id',
            'codigo',
            'nome',
            'secretaria',
            'setor',
            'objetivo',
            'descricao',
            'legislacao',
            'etapa_atual',
            'status',
            'prioridade',
            'prazo',
            'prioridade_label',
            'versao_atual',
            'criado_por',
            'criado_por_nome',
            'responsavel',
            'responsavel_nome',
            'aprovado_por',
            'aprovado_por_nome',
            'publicado_por',
            'publicado_por_nome',
            'submetido_em',
            'aprovado_em',
            'publicado_em',
            'criado_em',
            'atualizado_em',
            'bpmn_xml_atual',
            'entrevista',
            'versoes_bpmn',
            'feedbacks_ia',
            'revisoes_governanca',
            'exclusao',
        ]
        read_only_fields = [
            'id',
            'codigo',
            'criado_por',
            'criado_por_nome',
            'responsavel_nome',
            'aprovado_por',
            'aprovado_por_nome',
            'publicado_por',
            'publicado_por_nome',
            'submetido_em',
            'aprovado_em',
            'publicado_em',
            'criado_em',
            'atualizado_em',
            'bpmn_xml_atual',
            'versoes_bpmn',
            'feedbacks_ia',
            'revisoes_governanca',
            'exclusao',
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        usuario = getattr(request, 'user', None)
        if not (
            usuario is not None
            and usuario.is_authenticated
            and usuario.pk in (instance.criado_por_id, instance.responsavel_id)
        ):
            data.pop('entrevista', None)
        return data

    def get_bpmn_xml_atual(self, obj: Processo) -> str | None:
        versoes = list(obj.versoes_bpmn.all())
        if not versoes:
            return None
        return versoes[-1].bpmn_xml


class PerguntaEntrevistaSerializer(serializers.ModelSerializer):
    """DTO para listagem e gerenciamento das perguntas da entrevista guiada."""

    chave = serializers.CharField(max_length=50, required=False, allow_blank=True)
    ordem = serializers.IntegerField(required=False)

    class Meta:
        model = PerguntaEntrevista
        fields = [
            'id',
            'chave',
            'ordem',
            'titulo',
            'enunciado',
            'obrigatoria',
            'ativa',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'criado_em', 'atualizado_em']

    def validate_chave(self, value: str) -> str:
        from django.utils.text import slugify
        cleaned = slugify(value).replace('-', '_')
        if not cleaned:
            raise serializers.ValidationError('A chave deve conter caracteres alfanuméricos válidos.')
        instance = getattr(self, 'instance', None)
        qs = PerguntaEntrevista.objects.filter(chave=cleaned)
        if instance:
            qs = qs.exclude(pk=instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f'Já existe uma pergunta com a chave "{cleaned}".')
        return cleaned

    def create(self, validated_data):
        from django.db.models import Max
        from django.utils.text import slugify

        if not validated_data.get('chave'):
            base_slug = slugify(validated_data.get('titulo', '')).replace('-', '_')[:40] or 'pergunta'
            slug = base_slug
            counter = 1
            while PerguntaEntrevista.objects.filter(chave=slug).exists():
                slug = f'{base_slug}_{counter}'
                counter += 1
            validated_data['chave'] = slug

        if 'ordem' not in validated_data or validated_data['ordem'] is None:
            maior_ordem = PerguntaEntrevista.objects.aggregate(Max('ordem'))['ordem__max'] or 0
            validated_data['ordem'] = maior_ordem + 1

        return super().create(validated_data)


class ValidarRespostaEntrevistaSerializer(serializers.Serializer):
    """DTO para validação semântica de uma resposta individual da entrevista guiada."""

    chave_pergunta = serializers.CharField(max_length=50)
    titulo_pergunta = serializers.CharField(max_length=150)
    enunciado_pergunta = serializers.CharField()
    obrigatoria = serializers.BooleanField(default=False)
    resposta = serializers.CharField(allow_blank=True, required=False, default='')
    processo_id = serializers.CharField(allow_blank=True, required=False, default='')
    processo_nome = serializers.CharField(allow_blank=True, required=False, default='')
    processo_setor = serializers.CharField(allow_blank=True, required=False, default='')
    processo_objetivo = serializers.CharField(allow_blank=True, required=False, default='')
    respostas_anteriores = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        default=dict,
    )


class ConviteUsuarioSerializer(serializers.ModelSerializer):
    """DTO de leitura de convites/ativações exibidos no painel administrativo."""

    status_efetivo = serializers.CharField(read_only=True)
    link_ativacao = serializers.SerializerMethodField()
    criado_por_nome = serializers.CharField(source='criado_por.nome', read_only=True, default='')

    class Meta:
        model = ConviteUsuario
        fields = [
            'id',
            'tipo',
            'nome',
            'email',
            'secretaria',
            'setor',
            'cargo',
            'papel',
            'status',
            'status_efetivo',
            'link_ativacao',
            'criado_por_nome',
            'criado_em',
            'expira_em',
            'reenviado_em',
            'aceito_em',
        ]

    def get_link_ativacao(self, obj: ConviteUsuario) -> str:
        from django.conf import settings

        base = getattr(settings, 'FRONTEND_BASE_URL', 'http://localhost:5173').rstrip('/')
        return f'{base}/ativar-conta?token={obj.token}'


class ConviteUsuarioCreateSerializer(serializers.ModelSerializer):
    """DTO de escrita para convidar um servidor (Fluxo B — pré-cadastro)."""

    class Meta:
        model = ConviteUsuario
        fields = ['nome', 'email', 'secretaria', 'setor', 'papel', 'cargo']

    def validate_nome(self, value: str) -> str:
        if not value or not value.strip():
            raise serializers.ValidationError('Informe o nome do servidor convidado.')
        return value.strip()

    def validate_email(self, value: str) -> str:
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Já existe um usuário cadastrado com este e-mail.')
        pendentes = ConviteUsuario.objects.filter(
            email__iexact=email,
            status=StatusConvite.PENDENTE,
        )
        if pendentes.exists():
            raise serializers.ValidationError(
                'Já existe um convite pendente para este e-mail. Reenvie o convite existente.'
            )
        return email

    def validate_setor(self, value: str) -> str:
        if not value or not value.strip():
            raise serializers.ValidationError('Informe a unidade/setor do servidor convidado.')
        return value.strip()


class ConvitePublicoSerializer(serializers.ModelSerializer):
    """DTO público usado na tela de ativação/cadastro por token."""

    status_efetivo = serializers.CharField(read_only=True)

    class Meta:
        model = ConviteUsuario
        fields = [
            'nome',
            'email',
            'secretaria',
            'setor',
            'cargo',
            'papel',
            'tipo',
            'status_efetivo',
            'expira_em',
        ]


class AceitarConviteSerializer(serializers.Serializer):
    """DTO de conclusão do fluxo de convite/ativação."""

    token = serializers.CharField(max_length=64)
    password = serializers.CharField(write_only=True, validators=[validate_password])
    cpf = serializers.CharField(required=False, allow_blank=True, max_length=14)
    matricula = serializers.CharField(required=False, allow_blank=True, max_length=50)
    telefone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    cargo = serializers.CharField(required=False, allow_blank=True, max_length=120)
    setor = serializers.CharField(required=False, allow_blank=True, max_length=120)
    secretaria = serializers.CharField(required=False, allow_blank=True, max_length=120)


class EventoAuditoriaSerializer(serializers.ModelSerializer):
    """DTO de leitura da trilha de auditoria."""

    categoria_label = serializers.CharField(source='get_categoria_display', read_only=True)

    class Meta:
        model = EventoAuditoria
        fields = [
            'id',
            'categoria',
            'categoria_label',
            'acao',
            'descricao',
            'ator_email',
            'alvo_email',
            'ip',
            'metadados',
            'criado_em',
        ]


class ConfiguracaoSistemaSerializer(serializers.ModelSerializer):
    """DTO de leitura/escrita das configurações globais do sistema."""

    class Meta:
        model = ConfiguracaoSistema
        fields = [
            'nome_instituicao',
            'sigla_orgao',
            'email_remetente',
            'dominio_institucional',
            'exigir_email_institucional',
            'permitir_autocadastro',
            'notificacoes_email',
            'dias_expiracao_convite',
            'atualizado_em',
        ]
        read_only_fields = ['atualizado_em']

    def validate_dias_expiracao_convite(self, value: int) -> int:
        if value < 1 or value > 90:
            raise serializers.ValidationError('A validade do convite deve ficar entre 1 e 90 dias.')
        return value


class PerfilAcessoSerializer(serializers.Serializer):
    """DTO do catálogo de perfis de acesso (RBAC)."""

    valor = serializers.CharField()
    rotulo = serializers.CharField()
    descricao = serializers.CharField()
    permissoes = serializers.ListField(child=serializers.CharField())
    total_usuarios = serializers.IntegerField()


class HistoricoProcessoSerializer(serializers.ModelSerializer):
    """DTO da trilha de auditoria do processo."""

    tipo_label = serializers.CharField(source='get_tipo_display', read_only=True)
    autor_papel_label = serializers.SerializerMethodField()

    class Meta:
        model = HistoricoProcesso
        fields = [
            'id',
            'tipo',
            'tipo_label',
            'descricao',
            'autor',
            'autor_nome',
            'autor_papel',
            'autor_papel_label',
            'metadados',
            'criado_em',
        ]

    def get_autor_papel_label(self, obj: HistoricoProcesso) -> str:
        return dict(PapelUsuario.choices).get(obj.autor_papel, '')


class NotificacaoSerializer(serializers.ModelSerializer):
    """DTO da caixa de notificações do usuário autenticado."""

    processo_id = serializers.UUIDField(source='processo.id', read_only=True, default=None)
    processo_nome = serializers.CharField(source='processo.nome', read_only=True, default='')

    class Meta:
        model = Notificacao
        fields = [
            'id',
            'categoria',
            'titulo',
            'mensagem',
            'processo_id',
            'processo_nome',
            'lida',
            'criado_em',
        ]
        read_only_fields = ['id', 'categoria', 'titulo', 'mensagem', 'criado_em']


class OrientacaoConsultaSerializer(serializers.Serializer):
    """Payload público de abertura de consulta (sem autenticação)."""

    sessao_id = serializers.CharField(max_length=64, required=False, allow_blank=True, default='')
    pergunta = serializers.CharField(min_length=5, max_length=1000, trim_whitespace=True)


class OrientacaoMensagemSerializer(serializers.Serializer):
    """Payload público de continuação da conversa."""

    mensagem = serializers.CharField(min_length=1, max_length=1000, trim_whitespace=True)


class OrientacaoFeedbackSerializer(serializers.Serializer):
    """Avaliação de utilidade da resposta."""

    util = serializers.BooleanField()
    motivo = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')


class SinonimoOrientacaoSerializer(serializers.ModelSerializer):
    """Vocabulário editável pela administração (busca das Orientações)."""

    class Meta:
        model = SinonimoOrientacao
        fields = ['id', 'termo', 'sinonimos', 'observacao', 'ativo', 'criado_em', 'atualizado_em']
        read_only_fields = ['id', 'criado_em', 'atualizado_em']

    def validate_termo(self, valor: str) -> str:
        return (valor or '').strip().lower()

    def validate_sinonimos(self, valor):
        if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
            raise serializers.ValidationError('Informe uma lista de textos.')
        return [item.strip().lower() for item in valor if item and item.strip()]







