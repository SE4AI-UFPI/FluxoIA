from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AceitarConviteView,
    AdminAuditoriaView,
    AdminConfiguracaoView,
    AdminPerfisView,
    AdminResumoView,
    AdminSetoresView,
    ChangePasswordView,
    ConvitePublicoView,
    ConviteUsuarioViewSet,
    CustomTokenObtainPairView,
    MeView,
    NotificacaoViewSet,
    PerguntaEntrevistaViewSet,
    ProcessoViewSet,
    RegisterView,
    UserViewSet,
)
from .views_orientacoes import (
    OrientacaoConsultaView,
    OrientacaoFeedbackView,
    OrientacaoMensagemView,
    OrientacaoStatusView,
    SinonimoOrientacaoAdminViewSet,
)

router = DefaultRouter()
router.register(r'usuarios', UserViewSet, basename='usuario')
router.register(r'convites', ConviteUsuarioViewSet, basename='convite')
router.register(r'notificacoes', NotificacaoViewSet, basename='notificacao')
router.register(r'processos', ProcessoViewSet, basename='processo')
router.register(r'perguntas-entrevista', PerguntaEntrevistaViewSet, basename='pergunta-entrevista')
router.register(
    r'admin/sinonimos-orientacao',
    SinonimoOrientacaoAdminViewSet,
    basename='sinonimo-orientacao',
)

urlpatterns = [
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='auth-login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),
    path('convites/publico/<str:token>/', ConvitePublicoView.as_view(), name='convite-publico'),
    path('convites/aceitar/', AceitarConviteView.as_view(), name='convite-aceitar'),
    path('admin/resumo/', AdminResumoView.as_view(), name='admin-resumo'),
    path('admin/perfis/', AdminPerfisView.as_view(), name='admin-perfis'),
    path('admin/setores/', AdminSetoresView.as_view(), name='admin-setores'),
    path('admin/auditoria/', AdminAuditoriaView.as_view(), name='admin-auditoria'),
    path('admin/configuracoes/', AdminConfiguracaoView.as_view(), name='admin-configuracoes'),
    # Orientações — rotas públicas (sem autenticação)
    path('orientacoes/status/', OrientacaoStatusView.as_view(), name='orientacoes-status'),
    path('orientacoes/consultas/', OrientacaoConsultaView.as_view(), name='orientacoes-consulta'),
    path(
        'orientacoes/consultas/<uuid:consulta_id>/mensagens/',
        OrientacaoMensagemView.as_view(),
        name='orientacoes-mensagem',
    ),
    path(
        'orientacoes/consultas/<uuid:consulta_id>/feedback/',
        OrientacaoFeedbackView.as_view(),
        name='orientacoes-feedback',
    ),
    path('', include(router.urls)),
]
