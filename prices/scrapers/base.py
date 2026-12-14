import json
import logging
import re
import time
from dataclasses import dataclass
from decimal import Decimal

import requests
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


class BlockedError(Exception):
    """Sayt so'rovni rad etdi (403, captcha, login talab qilinadi)."""


@dataclass
class ScrapedItem:
    title: str
    price: Decimal
    url: str = ""
    old_price: Decimal | None = None
    image: str = ""
    in_stock: bool = True


def parse_price(value) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value)).quantize(Decimal("1"))
    digits = re.sub(r"[^\d.,]", "", str(value)).replace(",", ".")
    digits = digits.replace(" ", "")
    if digits.count(".") > 1:          # 1.250.000 -> 1250000
        digits = digits.replace(".", "")
    try:
        return Decimal(digits).quantize(Decimal("1")) if digits else None
    except Exception:
        return None


class BaseScraper:
    slug = ""
    delay = 1.0          # so'rovlar orasidagi pauza (sekund) — saytni ortiqcha yuklamaslik uchun
    timeout = 20

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "uz,ru;q=0.9"})

    def get(self, url, **kw):
        time.sleep(self.delay)
        r = self.session.get(url, timeout=self.timeout, **kw)
        if r.status_code in (401, 403, 429):
            raise BlockedError(f"{self.slug}: HTTP {r.status_code}")
        r.raise_for_status()
        if "captcha" in r.text[:20000].lower() or "не робот" in r.text[:20000]:
            raise BlockedError(f"{self.slug}: captcha")
        return r

    def search(self, term: str, limit: int = 20) -> list[ScrapedItem]:
        raise NotImplementedError


class HtmlScraper(BaseScraper):
    """Server tomonda render qilinadigan sahifalardan mahsulotlarni ajratadi.

    1) JSON-LD (schema.org Product / ItemList), 2) __NEXT_DATA__ / __NUXT__ JSON ichidan
    `name|title` + `price` maydonli obyektlarni qidiradi.
    """
    search_url = ""
    base_url = ""

    def search(self, term, limit=20):
        r = self.get(self.search_url.format(q=requests.utils.quote(term)))
        soup = BeautifulSoup(r.text, "html.parser")
        items = self._from_jsonld(soup) or self._from_app_state(soup)
        seen, out = set(), []
        for it in items:
            if it.title not in seen and it.price and it.price > 0:
                seen.add(it.title)
                out.append(it)
        return out[:limit]

    def _abs(self, url):
        if url and url.startswith("/"):
            return self.base_url + url
        return url or ""

    def _from_jsonld(self, soup):
        items = []
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.string or "")
            except Exception:
                continue
            stack = data if isinstance(data, list) else [data]
            while stack:
                node = stack.pop()
                if isinstance(node, list):
                    stack.extend(node)
                    continue
                if not isinstance(node, dict):
                    continue
                if node.get("@type") == "Product":
                    offers = node.get("offers") or {}
                    if isinstance(offers, list):
                        offers = offers[0] if offers else {}
                    price = parse_price(offers.get("price") or offers.get("lowPrice"))
                    img = node.get("image")
                    if isinstance(img, list):
                        img = img[0] if img else ""
                    if price:
                        items.append(ScrapedItem(node.get("name", ""), price, self._abs(node.get("url", "")),
                                                 image=img or ""))
                for key in ("itemListElement", "item", "@graph"):
                    if key in node:
                        stack.append(node[key])
        return items

    def _from_app_state(self, soup):
        items = []
        for sel in ("script#__NEXT_DATA__", "script#__NUXT_DATA__"):
            tag = soup.select_one(sel)
            if not tag or not tag.string:
                continue
            try:
                data = json.loads(tag.string)
            except Exception:
                continue
            self._walk(data, items)
        return items

    def _walk(self, node, items, depth=0):
        if depth > 25:
            return
        if isinstance(node, dict):
            title = node.get("name") or node.get("title") or node.get("name_uz") or node.get("name_ru")
            price = None
            for k in ("price", "sellPrice", "sale_price", "total_price", "minSellPrice"):
                if k in node and not isinstance(node[k], (dict, list)):
                    price = parse_price(node[k])
                    break
            if isinstance(title, str) and price and price > 1000:
                old = None
                for k in ("old_price", "fullPrice", "oldPrice", "minFullPrice"):
                    if k in node and not isinstance(node[k], (dict, list)):
                        old = parse_price(node[k])
                url = node.get("url") or node.get("slug") or ""
                img = node.get("image") or node.get("main_image") or ""
                if isinstance(img, dict):
                    img = img.get("url", "")
                if isinstance(img, list):
                    img = img[0] if img and isinstance(img[0], str) else ""
                items.append(ScrapedItem(title.strip(), price, self._abs(str(url)), old, str(img)))
            for v in node.values():
                self._walk(v, items, depth + 1)
        elif isinstance(node, list):
            for v in node:
                self._walk(v, items, depth + 1)
