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

router = DefaultRouter()
router.register(r'usuarios', UserViewSet, basename='usuario')
router.register(r'convites', ConviteUsuarioViewSet, basename='convite')
router.register(r'notificacoes', NotificacaoViewSet, basename='notificacao')
router.register(r'processos', ProcessoViewSet, basename='processo')
router.register(r'perguntas-entrevista', PerguntaEntrevistaViewSet, basename='pergunta-entrevista')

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
    path('', include(router.urls)),
]
