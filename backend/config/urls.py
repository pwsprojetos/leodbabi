from django.urls import include, path
from rest_framework.routers import DefaultRouter

from mercado_api import views

router = DefaultRouter()
router.register("categorias", views.CategoriaViewSet)
router.register("produtos", views.ProdutoViewSet)
router.register("lojas", views.LojaViewSet)
router.register("clientes", views.ClienteViewSet)
router.register("pedidos", views.PedidoViewSet)
router.register("itens-pedido", views.PedidoItemViewSet)
router.register("promocoes", views.PromocaoViewSet)
router.register("chamados", views.ChamadoViewSet, basename="chamado")
router.register("notificacoes", views.NotificacaoViewSet, basename="notificacao")

urlpatterns = [
    path("api/health/", views.HealthView.as_view()),
    path("api/auth/login/", views.LoginView.as_view()),
    path("api/auth/refresh/", views.RefreshView.as_view()),
    path("api/profile/", views.ProfileView.as_view()),
    path("api/preferences/", views.PreferencesView.as_view()),
    path("api/dashboard/", views.DashboardView.as_view()),
    path("api/", include(router.urls)),
]
