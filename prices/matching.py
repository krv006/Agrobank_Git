"""Turli saytlardagi bir xil mahsulotni bitta Product'ga bog'lash (oddiy token-moslik)."""
import re

from django.utils.text import slugify

from .models import Product

STOP = {"yangi", "original", "orginal", "новый", "новая", "оригинал", "sotiladi", "продаю", "srochno",
        "срочно", "uchun", "для", "va", "и", "with", "the", "gb", "гб", "tb", "rangi", "цвет"}


def tokens(title: str) -> set[str]:
    t = title.lower().replace("ё", "е")
    t = re.sub(r"(\d+)\s*(gb|гб|tb|тб)", r"\1\2", t)       # "256 GB" -> "256gb"
    words = re.findall(r"[a-zа-я0-9']+", t)
    return {w for w in words if w not in STOP and len(w) > 1}


def similarity(a: set, b: set) -> float:
    """Jaccard o'xshashligi; model raqamlari (15, 256gb, s23...) farq qilsa — 0."""
    if not a or not b:
        return 0.0
    nums = lambda s: {w for w in s if any(ch.isdigit() for ch in w)}
    if nums(a) != nums(b):
        return 0.0
    return len(a & b) / len(a | b)


class Matcher:
    def __init__(self, category, threshold=0.7):
        self.category = category
        self.threshold = threshold
        self.cache = [(p, tokens(p.name)) for p in Product.objects.filter(category=category)]

    def match_or_create(self, title, brand="", image=""):
        tk = tokens(title)
        best, score = None, 0.0
        for p, ptk in self.cache:
            s = similarity(tk, ptk)
            if s > score:
                best, score = p, s
        if best and score >= self.threshold:
            if image and not best.image:
                best.image = image
                best.save(update_fields=["image"])
            return best, False
        base = slugify(title, allow_unicode=False)[:240] or "product"
        slug, n = base, 1
        while Product.objects.filter(slug=slug).exists():
            n += 1
            slug = f"{base}-{n}"
        p = Product.objects.create(name=title[:255], slug=slug, brand=brand or title.split()[0][:100],
                                   category=self.category, image=image)
        self.cache.append((p, tk))
        return p, True
