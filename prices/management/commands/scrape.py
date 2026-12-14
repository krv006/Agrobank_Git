from datetime import date

from django.core.management.base import BaseCommand

from prices.catalog import ensure_catalog
from prices.matching import Matcher
from prices.models import Category, Marketplace, Offer, PriceHistory
from prices.scrapers.base import BlockedError
from prices.scrapers.sites import SCRAPERS


class Command(BaseCommand):
    help = "Marketplace'lardan real narxlarni yig'ish. Misol: python manage.py scrape --markets olx,olcha --limit 20"

    def add_arguments(self, parser):
        parser.add_argument("--markets", default=",".join(SCRAPERS), help="vergul bilan: " + ",".join(SCRAPERS))
        parser.add_argument("--categories", default="", help="kategoriya sluglari (bo'sh = hammasi)")
        parser.add_argument("--limit", type=int, default=20, help="har bir qidiruv so'zi uchun mahsulot soni")

    def handle(self, *args, **o):
        ensure_catalog()
        cats = Category.objects.all()
        if o["categories"]:
            cats = cats.filter(slug__in=o["categories"].split(","))
        today = date.today()
        summary = {}
        for mslug in o["markets"].split(","):
            mslug = mslug.strip()
            if mslug not in SCRAPERS:
                self.stderr.write(f"Noma'lum marketplace: {mslug}")
                continue
            market = Marketplace.objects.get(slug=mslug)
            scraper = SCRAPERS[mslug]()
            saved, blocked = 0, None
            for cat in cats:
                matcher = Matcher(cat)
                for term in filter(None, (t.strip() for t in cat.search_terms.split(","))):
                    try:
                        items = scraper.search(term, o["limit"])
                    except BlockedError as e:
                        blocked = str(e)
                        break
                    except Exception as e:  # tarmoq xatosi, sahifa tuzilmasi o'zgargan va h.k.
                        self.stderr.write(f"  {mslug}/{term}: {type(e).__name__}: {e}")
                        continue
                    for it in items:
                        product, _ = matcher.match_or_create(it.title, image=it.image)
                        offer, _ = Offer.objects.update_or_create(
                            product=product, marketplace=market,
                            defaults={"title": it.title[:300], "price": it.price, "old_price": it.old_price,
                                      "url": it.url[:600], "in_stock": it.in_stock, "is_demo": False})
                        PriceHistory.objects.update_or_create(offer=offer, date=today, defaults={"price": it.price})
                        saved += 1
                    self.stdout.write(f"  {mslug} | {cat.name} | '{term}': {len(items)} ta")
                if blocked:
                    break
            summary[mslug] = (saved, blocked)

        self.stdout.write("\nNatija:")
        for mslug, (saved, blocked) in summary.items():
            status = self.style.ERROR(f"BLOKLANGAN ({blocked})") if blocked and not saved else self.style.SUCCESS("OK")
            self.stdout.write(f"  {mslug:8} {saved:5} ta narx saqlandi  {status}")
