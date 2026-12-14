"""Narxlar indeksi hisob-kitobi.

Usul: bir nechta marketplace'da sotiladigan har bir mahsulot uchun o'rtacha narx olinadi.
Har bir taklif uchun nisbat = narx / o'rtacha narx. Marketplace indeksi shu nisbatlarning
o'rtachasi * 100. Ya'ni 100 = bozor o'rtachasi, 95 = o'rtachadan 5% arzon, 108 = 8% qimmat.
"""
from collections import defaultdict
from statistics import mean

from .models import Category, Marketplace, Offer


def _collect(category_slug=None):
    qs = Offer.objects.filter(in_stock=True).select_related("marketplace", "product__category")
    if category_slug:
        qs = qs.filter(product__category__slug=category_slug)
    by_product = defaultdict(list)
    for o in qs:
        by_product[o.product_id].append(o)
    return {pid: offers for pid, offers in by_product.items() if len(offers) >= 2}


def compute_index(category_slug=None):
    markets = {m.slug: m for m in Marketplace.objects.filter(is_active=True)}
    products = _collect(category_slug)

    ratios = defaultdict(list)                      # market -> [ratio]
    cat_ratios = defaultdict(lambda: defaultdict(list))  # cat -> market -> [ratio]
    wins = defaultdict(int)                         # market -> nechta mahsulotda eng arzon
    for offers in products.values():
        avg = mean(float(o.price) for o in offers)
        cheapest = min(offers, key=lambda o: o.price)
        wins[cheapest.marketplace.slug] += 1
        for o in offers:
            r = float(o.price) / avg
            ratios[o.marketplace.slug].append(r)
            cat_ratios[o.product.category.slug][o.marketplace.slug].append(r)

    overall = []
    for slug, m in markets.items():
        rs = ratios.get(slug, [])
        overall.append({
            "marketplace": m.name, "slug": slug, "color": m.color,
            "index": round(mean(rs) * 100, 1) if rs else None,
            "products": len(rs),
            "cheapest_count": wins.get(slug, 0),
            "cheapest_share": round(wins.get(slug, 0) / len(products) * 100, 1) if products else 0,
        })
    overall.sort(key=lambda x: (x["index"] is None, x["index"] or 0))
    for rank, row in enumerate(overall, 1):
        row["rank"] = rank if row["index"] is not None else None

    cats = {c.slug: c for c in Category.objects.all()}
    by_category = []
    for cslug, cat in cats.items():
        if category_slug and cslug != category_slug:
            continue
        row = {"category": cat.name, "slug": cslug, "icon": cat.icon, "values": {}}
        for mslug in markets:
            rs = cat_ratios.get(cslug, {}).get(mslug, [])
            row["values"][mslug] = round(mean(rs) * 100, 1) if rs else None
        vals = {k: v for k, v in row["values"].items() if v is not None}
        row["cheapest"] = min(vals, key=vals.get) if vals else None
        by_category.append(row)

    return {
        "compared_products": len(products),
        "method": "Indeks = (marketplace narxi / mahsulotning o'rtacha bozor narxi) o'rtachasi × 100. "
                  "100 dan past — arzon, yuqori — qimmat.",
        "overall": overall,
        "by_category": by_category,
    }
