from django.db import models
from django.db.models import Max, Min


class Marketplace(models.Model):
    """Narxlar olinadigan sayt: Uzum, OLX, Olcha, WB, Yandex Market, Chakana."""
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    url = models.URLField()
    color = models.CharField(max_length=7, default="#7000ff", help_text="Brend rangi (HEX)")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=8, default="🛒")
    # scraper qidiruv so'zlari (vergul bilan)
    search_terms = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    """Barcha marketplace'larda bir xil bo'lgan (normallashtirilgan) mahsulot."""
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True)
    brand = models.CharField(max_length=100, blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products")
    image = models.URLField(blank=True, max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name

    def price_range(self):
        agg = self.offers.filter(in_stock=True).aggregate(min=Min("price"), max=Max("price"))
        return agg["min"], agg["max"]


class Offer(models.Model):
    """Bitta marketplace'dagi mahsulot narxi."""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="offers")
    marketplace = models.ForeignKey(Marketplace, on_delete=models.CASCADE, related_name="offers")
    title = models.CharField(max_length=300, blank=True, help_text="Saytdagi asl nomi")
    price = models.DecimalField(max_digits=14, decimal_places=0)
    old_price = models.DecimalField(max_digits=14, decimal_places=0, null=True, blank=True)
    url = models.URLField(max_length=600, blank=True)
    in_stock = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False, help_text="Generatsiya qilingan demo narx")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("product", "marketplace")
        ordering = ["price"]

    def __str__(self):
        return f"{self.product} @ {self.marketplace}: {self.price}"


class PriceHistory(models.Model):
    offer = models.ForeignKey(Offer, on_delete=models.CASCADE, related_name="history")
    price = models.DecimalField(max_digits=14, decimal_places=0)
    date = models.DateField()

    class Meta:
        ordering = ["date"]
        unique_together = ("offer", "date")
