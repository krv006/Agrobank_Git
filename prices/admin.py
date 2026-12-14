from django.contrib import admin

from .models import Category, Marketplace, Offer, PriceHistory, Product


@admin.register(Marketplace)
class MarketplaceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "url", "is_active")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("icon", "name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class OfferInline(admin.TabularInline):
    model = Offer
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "brand", "category")
    list_filter = ("category",)
    search_fields = ("name", "brand")
    inlines = [OfferInline]


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("product", "marketplace", "price", "old_price", "in_stock", "is_demo", "updated_at")
    list_filter = ("marketplace", "is_demo", "in_stock")
    search_fields = ("product__name", "title")


admin.site.register(PriceHistory)
