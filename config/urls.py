from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from prices import views

router = DefaultRouter()
router.register("marketplaces", views.MarketplaceViewSet, basename="marketplace")
router.register("categories", views.CategoryViewSet, basename="category")
router.register("products", views.ProductViewSet, basename="product")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/index/", views.price_index, name="api-index"),
    path("api/compare/", views.compare, name="api-compare"),
    path("api/stats/", views.stats, name="api-stats"),

    # Swagger / OpenAPI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),

    path("", views.HomeView.as_view(), name="home"),
    path("product/<int:pk>/", views.ProductPageView.as_view(), name="product"),
    path("index/", views.IndexPageView.as_view(), name="price-index"),
    path("compare/", views.ComparePageView.as_view(), name="compare"),
]
