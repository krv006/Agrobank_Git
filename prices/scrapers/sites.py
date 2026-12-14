"""Har bir marketplace uchun scraper.

Holati (2026-12-09 dagi tekshiruv bo'yicha):
  olx      — ochiq JSON API (www.olx.uz/api/v1/offers), ishlaydi.
  olcha    — server-render HTML (Nuxt); JSON-LD / app state orqali ajratiladi.
  chakana  — Next.js HTML; __NEXT_DATA__ orqali ajratiladi.
  uzum     — sahifa JS bilan chiziladi, API avtorizatsiya talab qiladi → odatda bo'sh qaytadi.
  wb       — search API 403 qaytaradi (IP/geo cheklov).
  yandex   — captcha ko'rsatadi.
Bloklangan saytlarni chetlab o'tish (captcha yechish, yopiq tokenlar) qilinmaydi:
ular uchun rasmiy hamkorlik API yoki eksport fayli kerak.
"""
import logging
from decimal import Decimal

import requests

from .base import BaseScraper, HtmlScraper, ScrapedItem, parse_price

log = logging.getLogger(__name__)


def usd_rate() -> Decimal:
    """O'zbekiston Markaziy banki kursi (OLX'da narx ko'pincha y.e. da)."""
    try:
        r = requests.get("https://cbu.uz/uz/arkhiv-kursov-valyut/json/USD/", timeout=10)
        return Decimal(r.json()[0]["Rate"])
    except Exception:
        return Decimal("12000")


class OlxScraper(BaseScraper):
    slug = "olx"
    _rate = None

    def search(self, term, limit=20):
        if self._rate is None:
            OlxScraper._rate = usd_rate()
        items, offset = [], 0
        while len(items) < limit and offset < 200:
            r = self.get("https://www.olx.uz/api/v1/offers/",
                         params={"offset": offset, "limit": 40, "query": term})
            data = r.json().get("data", [])
            if not data:
                break
            for ad in data:
                price_param = next((p for p in ad.get("params", []) if p.get("key") == "price"), None)
                if not price_param:
                    continue
                val = price_param.get("value") or {}
                currency = (val.get("currency") or "").upper()
                if currency == "UZS":
                    price = parse_price(val.get("value"))
                elif val.get("converted_currency") == "UZS" and val.get("converted_value"):
                    price = parse_price(val["converted_value"])      # OLX o'zi so'mga o'girgan narx
                elif currency in ("UYE", "USD") and val.get("value"):
                    price = (parse_price(val["value"]) * self._rate).quantize(Decimal("1"))
                else:
                    price = None
                if not price or price < 1000:
                    continue
                photos = ad.get("photos") or []
                img = photos[0]["link"].replace("{width}", "400").replace("{height}", "400") if photos else ""
                items.append(ScrapedItem(ad.get("title", "").strip(), price, ad.get("url", ""), image=img))
            offset += 40
        return items[:limit]


class OlchaScraper(HtmlScraper):
    slug = "olcha"
    base_url = "https://olcha.uz"
    search_url = "https://olcha.uz/uz/search?q={q}"


class ChakanaScraper(HtmlScraper):
    slug = "chakana"
    base_url = "https://chakana.uz"
    search_url = "https://chakana.uz/search?q={q}"


class UzumScraper(HtmlScraper):
    slug = "uzum"
    base_url = "https://uzum.uz"
    search_url = "https://uzum.uz/uz/search?query={q}"


class WildberriesScraper(BaseScraper):
    slug = "wb"

    def search(self, term, limit=20):
        r = self.get("https://search.wb.ru/exactmatch/ru/common/v5/search",
                     params={"appType": 1, "curr": "uzs", "dest": -1257786, "query": term,
                             "resultset": "catalog", "page": 1})
        out = []
        for p in r.json().get("data", {}).get("products", [])[:limit]:
            price = parse_price((p.get("salePriceU") or 0) / 100)
            if price:
                out.append(ScrapedItem(f"{p.get('brand', '')} {p.get('name', '')}".strip(), price,
                                       f"https://www.wildberries.uz/catalog/{p.get('id')}/detail.aspx",
                                       parse_price((p.get("priceU") or 0) / 100)))
        return out


class YandexScraper(HtmlScraper):
    slug = "yandex"
    base_url = "https://market.yandex.uz"
    search_url = "https://market.yandex.uz/search?text={q}"


SCRAPERS = {s.slug: s for s in (UzumScraper, OlxScraper, OlchaScraper, WildberriesScraper,
                                YandexScraper, ChakanaScraper)}
