import json

from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.http import StreamingHttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    CategoriaEvento,
    ConviteUsuario,
    Notificacao,
    PapelUsuario,
    PerguntaEntrevista,
    Processo,
    StatusProcesso,
    User,
)
from .pagination import PaginacaoUsuarios
from .permissions import IsAdmin, IsAdminOrReadOnly, IsAdminOrSelf
from .serializers import (
    AceitarConviteSerializer,
    AjusteLayoutBPMNSerializer,
    ChangePasswordSerializer,
    ConfiguracaoSistemaSerializer,
    ConvitePublicoSerializer,
    ConviteUsuarioCreateSerializer,
    ConviteUsuarioSerializer,
    CustomTokenObtainPairSerializer,
    EventoAuditoriaSerializer,
    FeedbackFluxoIASerializer,
    HistoricoProcessoSerializer,
    NotificacaoSerializer,
    PerfilAcessoSerializer,
    PerguntaEntrevistaSerializer,
    ProcessoSerializer,
    RegisterSerializer,
    RevisaoGovernancaSerializer,
    UserSerializer,
    ValidarRespostaEntrevistaSerializer,
    VersaoFluxoBPMNSerializer,
)
from .services import admin_service, bpmn_ai_service, process_service, user_service
from .services.llm_client import LLMServiceError


class CustomTokenObtainPairView(TokenObtainPairView):
    """POST /api/auth/login/ -> Autentica com email + password e retorna tokens JWT + dados do usuário."""

    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        try:
            response = super().post(request, *args, **kwargs)
        except Exception:
            email = (request.data or {}).get('email', '')
            admin_service.registrar_evento(
                categoria=CategoriaEvento.AUTENTICACAO,
                acao='login_falhou',
                descricao=f'Tentativa de login malsucedida para {email}.',
                alvo_email=email,
                request=request,
            )
            raise

        email = (request.data or {}).get('email', '')
        usuario = User.objects.filter(email__iexact=email).first()
        if usuario is not None:
            # Base para ordenação e acompanhamento de acessos no painel.
            User.objects.filter(pk=usuario.pk).update(ultimo_acesso=timezone.now())
        admin_service.registrar_evento(
            categoria=CategoriaEvento.AUTENTICACAO,
            acao='login',
            descricao=f'Login realizado por {usuario.nome if usuario else email}.',
            ator=usuario,
            alvo_email=email,
            request=request,
        )
        return response


class RegisterView(APIView):
    """POST /api/auth/register/ -> Controller HTTP de Auto-cadastro (Sign Up)."""

    permission_classes = [AllowAny]

    def post(self, request):
        from .models import ConfiguracaoSistema

        if not ConfiguracaoSistema.carregar().permitir_autocadastro:
            return Response(
                {'detail': 'O autocadastro está desabilitado nesta instituição.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        resultado = user_service.registrar_usuario_com_tokens(dados=serializer.validated_data)

        return Response(
            {
                'user': UserSerializer(resultado['user']).data,
                'refresh': resultado['refresh'],
                'access': resultado['access'],
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    """GET / PATCH /api/auth/me/ -> Controller HTTP do perfil do usuário autenticado."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(
            instance=request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        usuario_atualizado = user_service.atualizar_usuario(
            usuario_alvo=request.user,
            dados=serializer.validated_data,
            usuario_solicitante=request.user,
        )
        return Response(UserSerializer(usuario_atualizado).data)


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/ -> Controller HTTP de troca de senha."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        user_service.alterar_senha(
            usuario=request.user,
            nova_senha=serializer.validated_data['nova_senha'],
        )
        return Response({'detail': 'Senha alterada com sucesso.'}, status=status.HTTP_200_OK)


class ConvitePublicoView(APIView):
    """GET /api/convites/publico/<token>/ -> Dados do convite para a tela de ativação."""

    permission_classes = [AllowAny]

    def get(self, request, token):
        convite = admin_service.obter_convite_por_token(token)
        return Response(ConvitePublicoSerializer(convite).data)


class AceitarConviteView(APIView):
    """POST /api/convites/aceitar/ -> Conclui o cadastro/ativação e devolve os tokens JWT."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AceitarConviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = dict(serializer.validated_data)
        token = dados.pop('token')

        usuario = admin_service.aceitar_convite(token=token, dados=dados, request=request)

        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(usuario)
        return Response(
            {
                'user': UserSerializer(usuario).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class ConviteUsuarioViewSet(viewsets.GenericViewSet):
    """Controller HTTP de convites/ativações em /api/convites/."""

    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = ConviteUsuarioSerializer

    def get_queryset(self):
        return ConviteUsuario.objects.select_related('criado_por').all()

    def list(self, request):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    def create(self, request):
        serializer = ConviteUsuarioCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        convite = admin_service.criar_convite(
            dados=serializer.validated_data,
            criado_por=request.user,
            request=request,
        )
        return Response(
            ConviteUsuarioSerializer(convite).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    def reenviar(self, request, pk=None):
        convite = admin_service.reenviar_convite(
            self.get_object(), ator=request.user, request=request,
        )
        return Response(ConviteUsuarioSerializer(convite).data)

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        convite = admin_service.cancelar_convite(
            self.get_object(), ator=request.user, request=request,
        )
        return Response(ConviteUsuarioSerializer(convite).data)


class AdminResumoView(APIView):
    """GET /api/admin/resumo/ -> Indicadores do painel administrativo."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        return Response(admin_service.resumo_administrativo())


class AdminPerfisView(APIView):
    """GET /api/admin/perfis/ -> Catálogo de perfis de acesso e suas permissões."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        return Response(PerfilAcessoSerializer(admin_service.perfis_acesso(), many=True).data)


class AdminSetoresView(APIView):
    """GET /api/admin/setores/ -> Órgãos e unidades com contagem de usuários."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        return Response(admin_service.setores_agregados())


class AdminAuditoriaView(APIView):
    """GET /api/admin/auditoria/ -> Trilha de auditoria de acessos e ações."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        eventos = admin_service.listar_eventos(
            categoria=request.query_params.get('categoria'),
            termo=request.query_params.get('q'),
        )
        return Response(EventoAuditoriaSerializer(eventos, many=True).data)


class AdminConfiguracaoView(APIView):
    """GET / PATCH /api/admin/configuracoes/ -> Parâmetros globais do sistema."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from .models import ConfiguracaoSistema

        return Response(ConfiguracaoSistemaSerializer(ConfiguracaoSistema.carregar()).data)

    def patch(self, request):
        from .models import ConfiguracaoSistema

        serializer = ConfiguracaoSistemaSerializer(
            instance=ConfiguracaoSistema.carregar(),
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        configuracao = admin_service.atualizar_configuracao(
            dados=serializer.validated_data,
            usuario=request.user,
            request=request,
        )
        return Response(ConfiguracaoSistemaSerializer(configuracao).data)


class UserViewSet(viewsets.ModelViewSet):
    """Controller HTTP para CRUD de usuários em /api/usuarios/."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSelf]
    pagination_class = PaginacaoUsuarios

    def get_queryset(self):
        params = self.request.query_params
        return user_service.listar_usuarios(
            busca=params.get('busca'),
            nome=params.get('nome'),
            email=params.get('email'),
            matricula=params.get('matricula'),
            unidade=params.get('unidade'),
            papel=params.get('papel'),
            secretaria=params.get('secretaria'),
            setor=params.get('setor'),
            is_active=params.get('is_active'),
            ordenacao=params.get('ordering'),
            usuario_solicitante=self.request.user,
        )

    def perform_create(self, serializer):
        dados = dict(serializer.validated_data)
        senha_informada = bool(dados.get('password'))
        usuario = user_service.criar_usuario(dados=dados)
        serializer.instance = usuario

        if senha_informada:
            admin_service.registrar_evento(
                categoria=CategoriaEvento.USUARIOS,
                acao='usuario_criado',
                descricao=f'Usuário {usuario.nome} ({usuario.email}) cadastrado.',
                ator=self.request.user,
                alvo_email=usuario.email,
                request=self.request,
                metadados={'papel': usuario.papel, 'setor': usuario.setor},
            )
        else:
            # Fluxo A: conta criada sem senha + e-mail de ativação.
            admin_service.criar_convite_ativacao(
                usuario=usuario,
                criado_por=self.request.user,
                request=self.request,
            )

    def perform_update(self, serializer):
        alvo = self.get_object()
        campos_alterados = list(serializer.validated_data.keys())
        estava_ativo = alvo.is_active

        serializer.instance = user_service.atualizar_usuario(
            usuario_alvo=alvo,
            dados=serializer.validated_data,
            usuario_solicitante=self.request.user,
        )

        # Ativação/desativação é registrada com ação própria para a auditoria
        # distinguir mudança de status de uma edição cadastral.
        apenas_status = campos_alterados == ['is_active'] and alvo.is_active != estava_ativo
        if apenas_status:
            situacao = 'ativado' if alvo.is_active else 'desativado'
            acao = f'usuario_{situacao}'
            descricao = f'Usuário {alvo.nome} ({alvo.email}) {situacao}.'
        else:
            acao = 'usuario_atualizado'
            descricao = f'Usuário {alvo.nome} ({alvo.email}) atualizado.'

        admin_service.registrar_evento(
            categoria=CategoriaEvento.USUARIOS,
            acao=acao,
            descricao=descricao,
            ator=self.request.user,
            alvo_email=alvo.email,
            request=self.request,
            metadados={'campos': campos_alterados},
        )

    def perform_destroy(self, instance):
        admin_service.registrar_evento(
            categoria=CategoriaEvento.USUARIOS,
            acao='usuario_removido',
            descricao=f'Usuário {instance.nome} ({instance.email}) removido.',
            ator=self.request.user,
            alvo_email=instance.email,
            request=self.request,
        )
        user_service.remover_usuario(usuario_alvo=instance)


class NotificacaoViewSet(viewsets.GenericViewSet):
    """Controller HTTP das notificações internas do usuário autenticado."""

    permission_classes = [IsAuthenticated]
    serializer_class = NotificacaoSerializer

    def get_queryset(self):
        return Notificacao.objects.filter(destinatario=self.request.user).select_related('processo')

    def list(self, request):
        notificacoes = self.get_queryset()[:50]
        return Response(self.get_serializer(notificacoes, many=True).data)

    @action(detail=False, methods=['get'], url_path='nao-lidas')
    def nao_lidas(self, request):
        total = self.get_queryset().filter(lida=False).count()
        return Response({'total': total})

    @action(detail=True, methods=['post'], url_path='marcar-lida')
    def marcar_lida(self, request, pk=None):
        notificacao = self.get_object()
        notificacao.lida = True
        notificacao.save(update_fields=['lida'])
        return Response(self.get_serializer(notificacao).data)

    @action(detail=False, methods=['post'], url_path='marcar-todas-lidas')
    def marcar_todas_lidas(self, request):
        atualizadas = self.get_queryset().filter(lida=False).update(lida=True)
        return Response({'atualizadas': atualizadas})


class ProcessoViewSet(viewsets.ModelViewSet):
    """Controller HTTP para processos, entrevista guiada, versões BPMN, feedback IA e governança."""

    serializer_class = ProcessoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        params = self.request.query_params
        return process_service.listar_processos(
            usuario=self.request.user,
            status=params.get('status'),
            setor=params.get('setor'),
            busca=params.get('search') or params.get('busca'),
        )

    def perform_create(self, serializer):
        serializer.instance = process_service.criar_processo(
            usuario=self.request.user,
            dados=serializer.validated_data,
        )

    def perform_update(self, serializer):
        serializer.instance = process_service.atualizar_processo(
            processo=self.get_object(),
            dados=serializer.validated_data,
            usuario=self.request.user,
        )

    def perform_destroy(self, instance):
        process_service.excluir_processo(
            processo=instance,
            usuario=self.request.user,
            motivo=self.request.data.get('motivo', ''),
        )

    @action(detail=False, methods=['get'], url_path='excluidos')
    def excluidos(self, request):
        if request.user.papel != PapelUsuario.ADMIN:
            raise PermissionDenied('Apenas administradores podem consultar exclusões de processos.')

        processos = Processo.objects.filter(status=StatusProcesso.EXCLUIDO).select_related(
            'criado_por',
            'exclusao__usuario',
            'entrevista',
        ).prefetch_related('versoes_bpmn__gerado_por', 'feedbacks_ia__autor', 'revisoes_governanca__revisor')
        return Response(self.get_serializer(processos, many=True).data)

    @action(detail=True, methods=['post'], url_path='versoes-bpmn')
    def versoes_bpmn(self, request, pk=None):
        processo = self.get_object()
        serializer = VersaoFluxoBPMNSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        process_service.registrar_versao_bpmn(
            processo=processo,
            usuario=request.user,
            dados=serializer.validated_data,
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch'], url_path='layout-bpmn')
    def layout_bpmn(self, request, pk=None):
        """PATCH /api/processos/{id}/layout-bpmn/ -> persiste ajuste visual sem nova versão funcional."""
        processo = self.get_object()
        serializer = AjusteLayoutBPMNSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        process_service.registrar_ajuste_layout_bpmn(
            processo=processo,
            usuario=request.user,
            bpmn_xml=serializer.validated_data['bpmn_xml'],
            motivo=serializer.validated_data.get('motivo_alteracao', ''),
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='publicar')
    def publicar(self, request, pk=None):
        """POST /api/processos/{id}/publicar/ -> aval final do coordenador; publica o processo homologado."""
        processo = self.get_object()
        process_service.publicar_processo(
            processo=processo,
            usuario=request.user,
            parecer=(request.data.get('parecer') or '').strip(),
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='devolver-supervisao')
    def devolver_supervisao(self, request, pk=None):
        """POST /api/processos/{id}/devolver-supervisao/ -> coordenador recusa o aval e devolve ao supervisor."""
        processo = self.get_object()
        process_service.devolver_para_supervisao(
            processo=processo,
            usuario=request.user,
            parecer=request.data.get('parecer') or '',
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='historico')
    def historico(self, request, pk=None):
        """GET /api/processos/{id}/historico/ -> trilha de auditoria do fluxo."""
        processo = self.get_object()
        eventos = processo.historico.select_related('autor').all()
        return Response(HistoricoProcessoSerializer(eventos, many=True).data)

    @action(detail=False, methods=['get'], url_path='responsaveis-disponiveis')
    def responsaveis_disponiveis(self, request):
        """GET /api/processos/responsaveis-disponiveis/ -> operacionais do escopo do gestor."""
        if request.user.papel not in (
            PapelUsuario.SUPERVISOR,
            PapelUsuario.COORDENADOR,
            PapelUsuario.ADMIN,
        ):
            raise PermissionDenied('Apenas supervisores ou coordenadores podem atribuir demandas.')

        candidatos = User.objects.filter(papel=PapelUsuario.OPERACIONAL, is_active=True)
        setores = process_service.setores_do_usuario(request.user)
        if request.user.papel != PapelUsuario.ADMIN and setores:
            candidatos = candidatos.filter(setor__in=setores)

        return Response(
            [
                {'id': str(usuario.pk), 'nome': usuario.nome, 'email': usuario.email, 'setor': usuario.setor}
                for usuario in candidatos.order_by('nome')
            ]
        )

    @action(detail=True, methods=['post'], url_path='gerar-bpmn-ia')
    def gerar_bpmn_ia(self, request, pk=None):
        processo = self.get_object()

        if processo.status not in process_service.STATUS_PRE_VALIDACAO:
            return Response(
                {
                    'detail': (
                        'A geração por IA só é permitida antes do envio para validação '
                        '(Rascunho, Entrevista, Modelagem, Avaliação ou Correção Solicitada).'
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        respostas_payload = request.data.get('respostas')
        if isinstance(respostas_payload, dict) and respostas_payload:
            process_service.atualizar_processo(
                processo=processo,
                dados={'entrevista': {'respostas': respostas_payload}},
                usuario=request.user,
            )
            processo.refresh_from_db()

        usar_stream = (
            request.query_params.get('stream') == '1'
            or request.data.get('stream') is True
        )

        if usar_stream:
            def stream_eventos():
                try:
                    for evento in bpmn_ai_service.gerar_fluxo_bpmn_com_ia_stream(
                        processo=processo,
                        usuario=request.user,
                    ):
                        if evento.get('type') == 'complete':
                            processo_atualizado = self.get_queryset().get(pk=processo.pk)
                            evento = {
                                **evento,
                                'processo': self.get_serializer(processo_atualizado).data,
                            }
                        yield json.dumps(evento, cls=DjangoJSONEncoder, ensure_ascii=False) + '\n'
                except LLMServiceError as exc:
                    yield json.dumps({'type': 'error', 'detail': str(exc)}, ensure_ascii=False) + '\n'
                except Exception as exc:
                    yield json.dumps(
                        {'type': 'error', 'detail': f'Falha inesperada na geração com IA: {exc}'},
                        ensure_ascii=False,
                    ) + '\n'

            resp = StreamingHttpResponse(stream_eventos(), content_type='application/x-ndjson')
            resp['Cache-Control'] = 'no-cache'
            resp['X-Accel-Buffering'] = 'no'
            return resp

        try:
            bpmn_ai_service.gerar_fluxo_bpmn_com_ia(
                processo=processo,
                usuario=request.user,
            )
        except LLMServiceError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='submeter')
    def submeter(self, request, pk=None):
        processo = self.get_object()
        serializer = FeedbackFluxoIASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        process_service.submeter_processo(
            processo=processo,
            usuario=request.user,
            dados_feedback=serializer.validated_data,
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='revisar')
    def revisar(self, request, pk=None):
        if request.user.papel not in (PapelUsuario.ADMIN, PapelUsuario.SUPERVISOR):
            return Response(
                {'detail': 'Apenas supervisores ou administradores podem revisar processos.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        processo = self.get_object()
        serializer = RevisaoGovernancaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        process_service.revisar_processo_governanca(
            processo=processo,
            revisor=request.user,
            dados_revisao=serializer.validated_data,
        )
        processo_atualizado = self.get_queryset().get(pk=processo.pk)
        return Response(self.get_serializer(processo_atualizado).data, status=status.HTTP_200_OK)


class PerguntaEntrevistaViewSet(viewsets.ModelViewSet):
    """
    CRUD completo de Perguntas da Entrevista Guiada.
    - GET /api/perguntas-entrevista/: lista perguntas ativas (ou todas se admin passar ?todas=true).
    - POST, PUT, PATCH, DELETE: restrito a administradores (papel == 'admin').
    - POST /api/perguntas-entrevista/reordenar/: atualiza ordem das perguntas.
    """

    serializer_class = PerguntaEntrevistaSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        todas = self.request.query_params.get('todas', '').lower() in ('true', '1')
        if user and user.is_authenticated and user.papel == PapelUsuario.ADMIN and todas:
            return PerguntaEntrevista.objects.all().order_by('ordem')
        return PerguntaEntrevista.objects.filter(ativa=True).order_by('ordem')

    def destroy(self, request, *args, **kwargs):
        """
        Por padrão, realiza exclusão lógica (desativação).
        Se passado ?force=true, realiza exclusão física.
        """
        instance = self.get_object()
        force = request.query_params.get('force', '').lower() in ('true', '1')
        if force:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        instance.ativa = False
        instance.save(update_fields=['ativa', 'atualizado_em'])
        return Response(
            {'detail': f'Pergunta "{instance.titulo}" desativada com sucesso.'},
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['post'], url_path='reordenar')
    def reordenar(self, request):
        """
        Reordena as perguntas com base na lista de IDs enviada.
        Payload esperado: {"ordem_ids": ["uuid-1", "uuid-2", ...]}
        """
        ordem_ids = request.data.get('ordem_ids', [])
        if not isinstance(ordem_ids, list) or not ordem_ids:
            return Response(
                {'detail': 'Envie uma lista com os IDs das perguntas no campo "ordem_ids".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            for idx, pid in enumerate(ordem_ids, start=1):
                PerguntaEntrevista.objects.filter(id=pid).update(ordem=idx)

        perguntas = PerguntaEntrevista.objects.all().order_by('ordem')
        return Response(self.get_serializer(perguntas, many=True).data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=['post'],
        url_path='validar-resposta',
        permission_classes=[IsAuthenticated],
    )
    def validar_resposta(self, request):
        """
        POST /api/perguntas-entrevista/validar-resposta/
        Avalia se a resposta dada pelo usuário a uma pergunta da entrevista é válida, vaga ou inválida.
        """
        serializer = ValidarRespostaEntrevistaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data

        resultado = bpmn_ai_service.validar_resposta_entrevista_com_ia(
            chave_pergunta=dados['chave_pergunta'],
            titulo_pergunta=dados['titulo_pergunta'],
            enunciado_pergunta=dados['enunciado_pergunta'],
            obrigatoria=dados['obrigatoria'],
            resposta=dados.get('resposta', ''),
            processo_id=dados.get('processo_id', ''),
            processo_nome=dados.get('processo_nome', ''),
            processo_setor=dados.get('processo_setor', ''),
            processo_objetivo=dados.get('processo_objetivo', ''),
            respostas_anteriores=dados.get('respostas_anteriores') or {},
            usuario=request.user,
            usuario_email=getattr(request.user, 'email', None),
        )
        return Response(resultado.model_dump(), status=status.HTTP_200_OK)


