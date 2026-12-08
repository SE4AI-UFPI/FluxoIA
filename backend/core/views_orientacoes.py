"""
Views públicas do módulo de Orientações.

Diferente do restante da API, estas rotas não exigem autenticação: são o canal de
apoio operacional aberto ao cidadão. A proteção vem de
``authentication_classes = []`` (nenhum JWT é tentado), da flag
``ORIENTACOES_ENABLED`` e dos dois throttles dedicados (sessão e IP).
"""

from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SinonimoOrientacao
from .permissions import IsAdmin
from .serializers import (
    OrientacaoConsultaSerializer,
    OrientacaoFeedbackSerializer,
    OrientacaoMensagemSerializer,
    SinonimoOrientacaoSerializer,
)
from .services.orientacoes import service as orientacoes_service
from .throttling import OrientacaoIPThrottle, OrientacaoSessaoThrottle

MENSAGEM_DESABILITADO = 'O serviço de Orientações não está habilitado neste ambiente.'


def _ip_do_request(request) -> str | None:
    encaminhado = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if encaminhado:
        return encaminhado.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _sessao(request, informada: str = '') -> str:
    """Identificador anônimo: cabeçalho tem prioridade sobre o corpo da requisição."""
    return OrientacaoSessaoThrottle.sessao_do_request(request) or (informada or '')[:64]


class BaseOrientacaoPublicaView(APIView):
    """Base das rotas públicas de Orientações."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [OrientacaoSessaoThrottle, OrientacaoIPThrottle]

    @staticmethod
    def exigir_habilitado() -> None:
        if not orientacoes_service.habilitado():
            raise NotFound(MENSAGEM_DESABILITADO)


class OrientacaoStatusView(APIView):
    """GET /api/orientacoes/status/ — o frontend usa para exibir ou esconder o acesso."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(orientacoes_service.status_do_servico())


class OrientacaoConsultaView(BaseOrientacaoPublicaView):
    """POST /api/orientacoes/consultas/ — abre uma consulta e devolve a primeira resposta."""

    def post(self, request):
        self.exigir_habilitado()
        serializer = OrientacaoConsultaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dados = orientacoes_service.consultar(
            sessao_id=_sessao(request, serializer.validated_data.get('sessao_id', '')),
            texto=serializer.validated_data['pergunta'],
            ip=_ip_do_request(request),
        )
        return Response(dados, status=status.HTTP_201_CREATED)


class OrientacaoMensagemView(BaseOrientacaoPublicaView):
    """POST /api/orientacoes/consultas/<id>/mensagens/ — continua a conversa."""

    def post(self, request, consulta_id):
        self.exigir_habilitado()
        serializer = OrientacaoMensagemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        consulta = orientacoes_service.obter_consulta(consulta_id)
        if consulta is None:
            raise NotFound('Consulta não encontrada ou expirada.')

        sessao = _sessao(request)
        if sessao and consulta.sessao_id and sessao != consulta.sessao_id:
            raise NotFound('Consulta não encontrada ou expirada.')

        dados = orientacoes_service.continuar(
            consulta=consulta,
            texto=serializer.validated_data['mensagem'],
        )
        if dados.get('status') == 'erro':
            return Response(dados, status=status.HTTP_502_BAD_GATEWAY)
        return Response(dados)


class OrientacaoFeedbackView(BaseOrientacaoPublicaView):
    """POST /api/orientacoes/consultas/<id>/feedback/ — avalia a resposta recebida."""

    def post(self, request, consulta_id):
        self.exigir_habilitado()
        serializer = OrientacaoFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        consulta = orientacoes_service.obter_consulta(consulta_id)
        if consulta is None:
            raise NotFound('Consulta não encontrada ou expirada.')

        sessao = _sessao(request)
        if sessao and consulta.sessao_id and sessao != consulta.sessao_id:
            raise NotFound('Consulta não encontrada ou expirada.')

        feedback = orientacoes_service.registrar_feedback(
            consulta=consulta,
            util=serializer.validated_data['util'],
            motivo=serializer.validated_data.get('motivo', ''),
        )
        return Response(
            {'registrado': True, 'util': feedback.util},
            status=status.HTTP_201_CREATED,
        )


class SinonimoOrientacaoAdminViewSet(viewsets.ModelViewSet):
    """
    CRUD do vocabulário de sinônimos (somente administração).

    É o "admin" da tabela de sinônimos: o projeto não usa ``django.contrib.admin``
    e o ``User`` não possui ``is_staff``, então a edição acontece pela API do
    Painel Administrativo. A interface dedicada fica fora do escopo desta fase.
    """

    serializer_class = SinonimoOrientacaoSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = SinonimoOrientacao.objects.all()

    def get_queryset(self):
        queryset = SinonimoOrientacao.objects.all()
        termo = self.request.query_params.get('search') or self.request.query_params.get('termo')
        if termo:
            queryset = queryset.filter(termo__icontains=termo)
        return queryset

