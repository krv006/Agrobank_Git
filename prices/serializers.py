from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Category, Marketplace, Offer, PriceHistory, Product


class DiffSerializer(serializers.Serializer):
    amount = serializers.IntegerField(help_text="Eng arzon narxdan farq, so'm")
    percent = serializers.FloatField(help_text="Eng arzon narxdan farq, %")


class CheapestSerializer(serializers.Serializer):
    marketplace = serializers.CharField()
    slug = serializers.CharField()
    price = serializers.IntegerField()


class MarketplaceSerializer(serializers.ModelSerializer):
    offers_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Marketplace
        fields = ("id", "name", "slug", "url", "color", "offers_count")


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "icon", "products_count")


class OfferShortSerializer(serializers.ModelSerializer):
    marketplace = serializers.SlugRelatedField(slug_field="slug", read_only=True)

    class Meta:
        model = Offer
        fields = ("marketplace", "price", "old_price", "in_stock")


class PriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceHistory
        fields = ("date", "price")


class OfferSerializer(serializers.ModelSerializer):
    marketplace = MarketplaceSerializer(read_only=True)
    history = PriceHistorySerializer(many=True, read_only=True)
    diff_from_min = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = ("id", "marketplace", "title", "price", "old_price", "url", "in_stock",
                  "is_demo", "updated_at", "diff_from_min", "history")

    @extend_schema_field(DiffSerializer(allow_null=True))
    def get_diff_from_min(self, obj):
        min_price = self.context.get("min_price")
        if not min_price:
            return None
        return {"amount": int(obj.price - min_price),
                "percent": round(float((obj.price - min_price) / min_price * 100), 1)}


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    min_price = serializers.DecimalField(max_digits=14, decimal_places=0, read_only=True)
    max_price = serializers.DecimalField(max_digits=14, decimal_places=0, read_only=True)
    offers_count = serializers.IntegerField(read_only=True)
    savings_percent = serializers.SerializerMethodField()
    offers = OfferShortSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ("id", "name", "slug", "brand", "image", "category", "min_price", "max_price",
                  "offers_count", "savings_percent", "offers")

    def get_savings_percent(self, obj) -> float:
        if obj.min_price and obj.max_price and obj.max_price > 0:
            return round(float((obj.max_price - obj.min_price) / obj.max_price * 100), 1)
        return 0


class ProductDetailSerializer(ProductListSerializer):
    offers = serializers.SerializerMethodField()
    cheapest = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + ("cheapest",)

    def _offers(self, obj):
        return [o for o in obj.offers.all() if o.in_stock]

    @extend_schema_field(OfferSerializer(many=True))
    def get_offers(self, obj):
        offers = sorted(obj.offers.all(), key=lambda o: (not o.in_stock, o.price))
        ctx = {"min_price": obj.min_price}
        return OfferSerializer(offers, many=True, context=ctx).data

    @extend_schema_field(CheapestSerializer(allow_null=True))
    def get_cheapest(self, obj):
        offers = self._offers(obj)
        if not offers:
            return None
        best = min(offers, key=lambda o: o.price)
        return {"marketplace": best.marketplace.name, "slug": best.marketplace.slug, "price": int(best.price)}


# ---------- Swagger uchun javob sxemalari (function view'lar) ----------
class IndexOverallSerializer(serializers.Serializer):
    marketplace = serializers.CharField()
    slug = serializers.CharField()
    color = serializers.CharField()
    index = serializers.FloatField(allow_null=True, help_text="100 = bozor o'rtachasi")
    products = serializers.IntegerField(help_text="Hisobga olingan narxlar soni")
    cheapest_count = serializers.IntegerField()
    cheapest_share = serializers.FloatField(help_text="Necha % mahsulotda eng arzon")
    rank = serializers.IntegerField(allow_null=True)


class IndexCategorySerializer(serializers.Serializer):
    category = serializers.CharField()
    slug = serializers.CharField()
    icon = serializers.CharField()
    values = serializers.DictField(child=serializers.FloatField(allow_null=True),
                                   help_text="marketplace slug -> indeks")
    cheapest = serializers.CharField(allow_null=True)


class PriceIndexSerializer(serializers.Serializer):
    compared_products = serializers.IntegerField()
    method = serializers.CharField()
    overall = IndexOverallSerializer(many=True)
    by_category = IndexCategorySerializer(many=True)


class StatsSerializer(serializers.Serializer):
    products = serializers.IntegerField()
    categories = serializers.IntegerField()
    marketplaces = serializers.IntegerField()
    offers = serializers.IntegerField()
    demo_offers = serializers.IntegerField()
