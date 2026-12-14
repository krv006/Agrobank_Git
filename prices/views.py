import django_filters
from django.db.models import Count, Max, Min, Prefetch, Q
from django.views.generic import TemplateView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Category, Marketplace, Offer, PriceHistory, Product
from .serializers import (CategorySerializer, MarketplaceSerializer, PriceIndexSerializer,
                          ProductDetailSerializer, ProductListSerializer, StatsSerializer)
from .services import compute_index


# ---------- API ----------
def product_queryset(detail=False):
    stock = Q(offers__in_stock=True)
    qs = (Product.objects.select_related("category")
          .annotate(min_price=Min("offers__price", filter=stock),
                    max_price=Max("offers__price", filter=stock),
                    offers_count=Count("offers", filter=stock, distinct=True)))
    offers = Offer.objects.select_related("marketplace")
    if detail:
        offers = offers.prefetch_related(Prefetch("history", queryset=PriceHistory.objects.order_by("date")))
    return qs.prefetch_related(Prefetch("offers", queryset=offers))


@extend_schema_view(
    list=extend_schema(tags=["Marketplace'lar"], summary="Marketplace'lar ro'yxati"),
    retrieve=extend_schema(tags=["Marketplace'lar"], summary="Bitta marketplace (slug bo'yicha)"),
)
class MarketplaceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MarketplaceSerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return Marketplace.objects.filter(is_active=True).annotate(offers_count=Count("offers")).order_by("id")


@extend_schema_view(
    list=extend_schema(tags=["Kategoriyalar"], summary="15 ta kategoriya"),
    retrieve=extend_schema(tags=["Kategoriyalar"], summary="Bitta kategoriya (slug bo'yicha)"),
)
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CategorySerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(products_count=Count("products")).order_by("id")


class ProductFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name="category__slug")
    marketplace = django_filters.CharFilter(method="filter_marketplace")
    min_price = django_filters.NumberFilter(field_name="min_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="min_price", lookup_expr="lte")
    brand = django_filters.CharFilter(field_name="brand", lookup_expr="iexact")
    min_offers = django_filters.NumberFilter(field_name="offers_count", lookup_expr="gte")

    class Meta:
        model = Product
        fields = ("category", "brand")

    def filter_marketplace(self, qs, name, value):
        return qs.filter(offers__marketplace__slug=value).distinct()


@extend_schema_view(
    list=extend_schema(tags=["Mahsulotlar"], summary="Mahsulotlar: filtr, qidiruv, saralash"),
    retrieve=extend_schema(tags=["Mahsulotlar"], summary="Mahsulot: barcha do'kon narxlari va narx tarixi"),
)
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Mahsulotlar ro'yxati va narx solishtirish.

    Filtrlar: ?category=<slug>&marketplace=<slug>&brand=&min_price=&max_price=&min_offers=
    Qidiruv: ?search=iphone   Saralash: ?ordering=min_price | -min_price | -offers_count | name
    """
    filterset_class = ProductFilter
    search_fields = ("name", "brand")
    ordering_fields = ("min_price", "max_price", "offers_count", "name", "id")
    ordering = ("id",)

    def get_queryset(self):
        return product_queryset(detail=self.action == "retrieve")

    def get_serializer_class(self):
        return ProductDetailSerializer if self.action == "retrieve" else ProductListSerializer


@extend_schema(
    tags=["Narx indeksi"], summary="Marketplace'lar narx indeksi", responses=PriceIndexSerializer,
    parameters=[OpenApiParameter("category", OpenApiTypes.STR, description="Kategoriya slug, masalan: smartfonlar")],
)
@api_view(["GET"])
def price_index(request):
    """Marketplace'lar narx indeksi. ?category=<slug> bilan bitta kategoriya bo'yicha."""
    return Response(compute_index(request.query_params.get("category")))


@extend_schema(
    tags=["Mahsulotlar"], summary="Mahsulotlarni yonma-yon solishtirish (6 tagacha)",
    responses=ProductDetailSerializer(many=True),
    parameters=[OpenApiParameter("ids", OpenApiTypes.STR, required=True, description="Vergul bilan ID'lar: 1,2,3")],
)
@api_view(["GET"])
def compare(request):
    """Bir nechta mahsulotni yonma-yon solishtirish: /api/compare/?ids=1,2,3"""
    ids = [int(i) for i in request.query_params.get("ids", "").split(",") if i.strip().isdigit()][:6]
    qs = product_queryset(detail=True).filter(id__in=ids)
    return Response(ProductDetailSerializer(qs, many=True).data)


@extend_schema(tags=["Statistika"], summary="Umumiy sonlar", responses=StatsSerializer)
@api_view(["GET"])
def stats(request):
    return Response({
        "products": Product.objects.count(),
        "categories": Category.objects.count(),
        "marketplaces": Marketplace.objects.filter(is_active=True).count(),
        "offers": Offer.objects.count(),
        "demo_offers": Offer.objects.filter(is_demo=True).count(),
    })


# ---------- HTML sahifalar ----------
class HomeView(TemplateView):
    template_name = "index.html"


class ProductPageView(TemplateView):
    template_name = "product.html"


class IndexPageView(TemplateView):
    template_name = "price_index.html"


class ComparePageView(TemplateView):
    template_name = "compare.html"
