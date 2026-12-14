"""Marketplace'lar va 15 ta kategoriya ro'yxati (bazani to'ldirish uchun)."""

MARKETPLACES = [
    # slug, nom, url, brend rangi
    ("uzum", "Uzum Market", "https://uzum.uz", "#7000ff"),
    ("olx", "OLX", "https://www.olx.uz", "#002f34"),
    ("olcha", "Olcha", "https://olcha.uz", "#ff6a00"),
    ("wb", "Wildberries", "https://www.wildberries.uz", "#cb11ab"),
    ("yandex", "Yandex Market", "https://market.yandex.uz", "#ffcc00"),
    ("chakana", "Chakana.uz", "https://chakana.uz", "#00a651"),
]

# slug, nom, ikon, scraper qidiruv so'zlari
CATEGORIES = [
    ("smartfonlar", "Smartfonlar", "📱", "iphone,samsung galaxy,xiaomi redmi"),
    ("noutbuklar", "Noutbuklar", "💻", "noutbuk,macbook,lenovo ideapad"),
    ("televizorlar", "Televizorlar", "📺", "televizor,smart tv"),
    ("planshetlar", "Planshetlar", "📲", "planshet,ipad,galaxy tab"),
    ("quloqchinlar", "Quloqchinlar", "🎧", "quloqchin,airpods,naushnik"),
    ("aqlli-soatlar", "Aqlli soatlar", "⌚", "smart watch,apple watch,aqlli soat"),
    ("maishiy-texnika", "Maishiy texnika", "🧺", "muzlatgich,kir yuvish mashinasi,changyutgich"),
    ("oshxona-texnikasi", "Oshxona texnikasi", "🍳", "multivarka,blender,mikroto'lqinli pech"),
    ("konditsionerlar", "Konditsionerlar", "❄️", "konditsioner,isitgich"),
    ("kompyuter-aksessuarlari", "Kompyuter aksessuarlari", "⌨️", "klaviatura,sichqoncha,monitor"),
    ("oyin-konsollari", "O'yin konsollari", "🎮", "playstation,xbox,nintendo"),
    ("gozallik", "Go'zallik va parvarish", "💄", "fen,atir,ustara"),
    ("oziq-ovqat", "Oziq-ovqat", "🛒", "kofe,choy,shokolad"),
    ("bolalar", "Bolalar uchun", "🧸", "pampers,o'yinchoq,bolalar aravachasi"),
    ("sport", "Sport va dam olish", "🏋️", "velosiped,yugurish yo'lakchasi,gantel"),
]


def ensure_catalog():
    from .models import Category, Marketplace

    for slug, name, url, color in MARKETPLACES:
        Marketplace.objects.update_or_create(slug=slug, defaults={"name": name, "url": url, "color": color})
    for slug, name, icon, terms in CATEGORIES:
        Category.objects.update_or_create(slug=slug, defaults={"name": name, "icon": icon, "search_terms": terms})
