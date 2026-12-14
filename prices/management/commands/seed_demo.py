"""1000 ta mahsulot × 15 kategoriya × 6 marketplace demo narxlarini yaratadi.

Real scraping bloklangan saytlar uchun ham interfeys va indeksni sinash imkonini beradi.
Barcha yaratilgan narxlar `is_demo=True` bilan belgilanadi.
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from prices.catalog import ensure_catalog
from prices.models import Category, Marketplace, Offer, PriceHistory, Product

# kategoriya -> (brendlar, modellar, variantlar, narx oralig'i so'mda)
TEMPLATES = {
    "smartfonlar": (["Apple iPhone", "Samsung Galaxy", "Xiaomi Redmi", "Honor", "Tecno Spark", "Realme", "Vivo", "Oppo"],
                    ["13", "14", "15", "15 Pro", "16", "A15", "A25", "A35", "S24", "Note 13", "Note 14", "X9", "C65", "Y28"],
                    ["128GB", "256GB", "512GB", "8/256GB"], (1_400_000, 19_000_000)),
    "noutbuklar": (["Lenovo IdeaPad", "HP Pavilion", "Asus VivoBook", "Acer Aspire", "Apple MacBook", "Dell Inspiron", "MSI"],
                   ["3", "5", "Slim 3", "Air M2", "Air M3", "15", "Gaming", "Pro 14"],
                   ["i5/8GB/512GB", "i7/16GB/512GB", "Ryzen 5/16GB", "Ryzen 7/16GB/1TB"], (4_500_000, 28_000_000)),
    "televizorlar": (["Samsung", "LG", "Artel", "Shivaki", "Xiaomi Mi TV", "TCL", "Hisense", "Premier"],
                     ["Crystal UHD", "NanoCell", "Smart", "QLED", "A2", "P8", "Q6"],
                     ['32"', '43"', '50"', '55"', '65"'], (1_500_000, 18_000_000)),
    "planshetlar": (["Apple iPad", "Samsung Galaxy Tab", "Xiaomi Pad", "Lenovo Tab", "Honor Pad", "Huawei MatePad"],
                    ["10", "Air", "A9", "S9 FE", "6", "M10", "X9", "11"],
                    ["64GB", "128GB", "256GB"], (1_800_000, 14_000_000)),
    "quloqchinlar": (["Apple AirPods", "Samsung Galaxy Buds", "JBL", "Sony", "Xiaomi Buds", "Marshall", "Haylou"],
                     ["2", "3", "Pro", "FE", "Tune 520", "WH-1000XM5", "Major IV", "4 Lite"],
                     ["Oq", "Qora", "Ko'k"], (150_000, 4_800_000)),
    "aqlli-soatlar": (["Apple Watch", "Samsung Galaxy Watch", "Xiaomi Smart Band", "Huawei Watch", "Amazfit", "Haylou"],
                      ["SE", "Series 9", "Ultra 2", "6", "7", "Fit 3", "GTR 4", "Bip 5"],
                      ["40mm", "44mm", "46mm"], (250_000, 11_000_000)),
    "maishiy-texnika": (["Artel", "Samsung", "LG", "Shivaki", "Bosch", "Beko", "Hofmann", "Midea"],
                        ["muzlatgich", "kir yuvish mashinasi", "changyutgich", "idish yuvish mashinasi", "dazmol"],
                        ["Standart", "Inverter", "Premium", "No Frost"], (400_000, 15_000_000)),
    "oshxona-texnikasi": (["Philips", "Tefal", "Redmond", "Bosch", "Artel", "Xiaomi", "Vitek", "Polaris"],
                          ["multivarka", "blender", "mikroto'lqinli pech", "elektr choynak", "go'sht maydalagich", "kofe mashina"],
                          ["1.7L", "5L", "800W", "1200W", "Pro"], (150_000, 6_500_000)),
    "konditsionerlar": (["Artel", "Samsung", "LG", "Midea", "Gree", "Shivaki", "Haier", "Royal Clima"],
                        ["konditsioner", "inverter konditsioner", "isitgich"],
                        ["9000 BTU", "12000 BTU", "18000 BTU", "24000 BTU"], (2_500_000, 13_000_000)),
    "kompyuter-aksessuarlari": (["Logitech", "Razer", "HyperX", "A4Tech", "Samsung", "LG", "Xiaomi", "Defender"],
                                ["klaviatura", "sichqoncha", "monitor", "veb-kamera", "SSD disk", "USB hub"],
                                ["Simsiz", "Gaming", '24"', '27"', "1TB", "RGB"], (90_000, 5_500_000)),
    "oyin-konsollari": (["Sony PlayStation", "Microsoft Xbox", "Nintendo", "DualSense", "Steam Deck", "PS VR"],
                        ["5", "5 Slim", "Series S", "Series X", "Switch OLED", "Joystik", "2"],
                        ["Disk", "Digital", "512GB", "1TB"], (700_000, 11_000_000)),
    "gozallik": (["Philips", "Braun", "Dyson", "Rowenta", "Remington", "L'Oreal", "Nivea", "Chanel"],
                 ["fen", "ustara", "epilyator", "soch to'g'rilagich", "atir", "krem"],
                 ["Mini", "Pro", "50ml", "100ml", "Set"], (60_000, 7_500_000)),
    "oziq-ovqat": (["Nescafe", "Jacobs", "Lipton", "Ahmad Tea", "Milka", "Alpen Gold", "Barilla", "Nutella"],
                   ["kofe", "choy", "shokolad", "makaron", "pasta", "Gold kofe"],
                   ["100g", "250g", "500g", "1kg", "25 paket"], (15_000, 350_000)),
    "bolalar": (["Pampers", "Huggies", "LEGO", "Chicco", "Hot Wheels", "Barbie", "Joie", "Fisher-Price"],
                ["tagliklar", "konstruktor", "aravacha", "avtokreslo", "o'yinchoq mashina", "qo'g'irchoq"],
                ["3-o'lcham", "4-o'lcham", "Classic", "City", "Junior"], (60_000, 6_500_000)),
    "sport": (["Stels", "Forward", "Adidas", "Nike", "Torneo", "Kettler", "Xiaomi", "Demix"],
              ["velosiped", "yugurish yo'lakchasi", "gantel", "futbol to'pi", "elektr samokat", "fitnes gilam"],
              ["26\"", "29\"", "10kg", "20kg", "Pro", "Kids"], (80_000, 12_000_000)),
}

# Marketplace'ning umumiy narx siyosati (1.00 = bozor o'rtachasi)
MARKET_BIAS = {"uzum": 0.98, "olx": 0.93, "olcha": 1.02, "wb": 1.00, "yandex": 1.01, "chakana": 0.99}
MARKET_URLS = {
    "uzum": "https://uzum.uz/uz/search?query={q}",
    "olx": "https://www.olx.uz/list/q-{q}/",
    "olcha": "https://olcha.uz/uz/search?q={q}",
    "wb": "https://www.wildberries.uz/catalog/0/search.aspx?search={q}",
    "yandex": "https://market.yandex.uz/search?text={q}",
    "chakana": "https://chakana.uz/search?q={q}",
}


def round_price(x):
    step = 1000 if x < 1_000_000 else 10_000
    return Decimal(int(round(x / step) * step))


class Command(BaseCommand):
    help = "Demo ma'lumot: python manage.py seed_demo --products 1000 --reset"

    def add_arguments(self, parser):
        parser.add_argument("--products", type=int, default=1000)
        parser.add_argument("--days", type=int, default=30, help="narx tarixi necha kunlik")
        parser.add_argument("--reset", action="store_true", help="avvalgi demo ma'lumotni o'chirish")
        parser.add_argument("--seed", type=int, default=42)

    @transaction.atomic
    def handle(self, *args, **o):
        rnd = random.Random(o["seed"])
        ensure_catalog()
        if o["reset"]:
            Product.objects.filter(offers__is_demo=True).distinct().delete()
        markets = list(Marketplace.objects.filter(is_active=True))
        cats = list(Category.objects.all())
        per_cat = [o["products"] // len(cats) + (1 if i < o["products"] % len(cats) else 0) for i in range(len(cats))]

        # kategoriya darajasida har bir marketplace'ga kichik og'ish (indeks kategoriyalar bo'yicha farq qilishi uchun)
        cat_bias = {(c.slug, m.slug): rnd.uniform(-0.03, 0.03) for c in cats for m in markets}
        today = date.today()
        created = 0
        for cat, count in zip(cats, per_cat):
            brands, models, variants, (lo, hi) = TEMPLATES[cat.slug]
            names = set()
            attempts = 0
            while len(names) < count and attempts < count * 50:
                attempts += 1
                names.add(f"{rnd.choice(brands)} {rnd.choice(models)} {rnd.choice(variants)}")
            for name in sorted(names):
                slug = slugify(f"{cat.slug}-{name}")[:270]
                if Product.objects.filter(slug=slug).exists():
                    continue
                base = rnd.uniform(lo, hi)
                product = Product.objects.create(name=name, slug=slug, brand=name.split()[0], category=cat)
                k = rnd.randint(3, len(markets))
                for m in rnd.sample(markets, k):
                    factor = MARKET_BIAS.get(m.slug, 1) + cat_bias[(cat.slug, m.slug)] + rnd.gauss(0, 0.035)
                    price = round_price(base * factor)
                    old = round_price(float(price) * rnd.uniform(1.05, 1.3)) if rnd.random() < 0.35 else None
                    offer = Offer.objects.create(
                        product=product, marketplace=m, title=name, price=price, old_price=old,
                        url=MARKET_URLS[m.slug].format(q=name.replace(" ", "+")),
                        in_stock=rnd.random() > 0.05, is_demo=True)
                    # narx tarixi: orqaga qarab tasodifiy yurish
                    hist, p = [], float(price)
                    for d in range(o["days"]):
                        hist.append(PriceHistory(offer=offer, date=today - timedelta(days=d), price=round_price(p)))
                        p *= 1 + rnd.gauss(0, 0.012)
                    PriceHistory.objects.bulk_create(hist)
                created += 1
            self.stdout.write(f"  {cat.icon} {cat.name}: {len(names)} ta mahsulot")
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {created} ta mahsulot, {Offer.objects.count()} ta narx."))
