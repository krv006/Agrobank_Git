# Narx Indeks — marketplace narxlarini solishtirish

Uzum, OLX, Olcha, Wildberries, Yandex Market va Chakana.uz narxlarini 15 kategoriya bo'yicha
solishtiradi va har bir marketplace uchun **narx indeksini** hisoblaydi.

- Backend: Python, Django, Django REST Framework
- Frontend: oddiy HTML + CSS + vanilla JS (marketplace uslubida)
- Ma'lumotlar bazasi: SQLite (`db.sqlite3`)

## Ishga tushirish

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --products 1000 --reset   # 1000 ta mahsulot × 15 kategoriya (demo)
python manage.py scrape --markets olx --limit 20       # real narxlar (OLX)
python manage.py runserver
```

Sahifalar: http://localhost:8000/ (katalog), `/index/` (narx indeksi), `/compare/` (solishtirish),
`/product/<id>/`, `/admin/`.

## API

Hujjatlar: **Swagger UI** — http://localhost:8000/api/docs/ · ReDoc — http://localhost:8000/api/redoc/ ·
OpenAPI sxema — http://localhost:8000/api/schema/

| Endpoint | Tavsif |
|---|---|
| `GET /api/marketplaces/` | Marketplace'lar va narxlar soni |
| `GET /api/categories/` | 15 ta kategoriya va mahsulotlar soni |
| `GET /api/products/` | Mahsulotlar (24 tadan sahifalanadi) |
| `GET /api/products/{id}/` | Mahsulot: barcha do'kon narxlari, farq, 30 kunlik tarix |
| `GET /api/index/?category=<slug>` | Narx indeksi: umumiy va kategoriyalar kesimida |
| `GET /api/compare/?ids=1,2,3` | Mahsulotlarni yonma-yon solishtirish |
| `GET /api/stats/` | Umumiy sonlar |

`/api/products/` filtrlari: `category`, `marketplace`, `brand`, `min_price`, `max_price`,
`min_offers`, `search`, `ordering` (`min_price`, `-min_price`, `-offers_count`, `name`).

## Narx indeksi qanday hisoblanadi

Kamida 2 ta do'konda sotiladigan har bir mahsulot uchun o'rtacha narx olinadi. Har bir taklif uchun
`nisbat = narx / o'rtacha`. Marketplace indeksi = shu nisbatlarning o'rtachasi × 100.
**100 — bozor o'rtachasi, 95 — 5% arzon, 104 — 4% qimmat.** Hisob `prices/services.py` faylida.

## Ma'lumot manbalari (scraperlar)

| Sayt | Holati |
|---|---|
| OLX | ✅ Ochiq JSON API orqali ishlaydi (`converted_value` — so'mdagi narx) |
| Olcha | ⚠️ Qidiruv natijalari JavaScript bilan yuklanadi, HTML'da mahsulot yo'q → 0 ta |
| Chakana.uz | ⚠️ Qidiruv sahifasi manzili topilmadi (404), natijalar JS bilan yuklanadi |
| Uzum | ⛔ API avtorizatsiya talab qiladi |
| Wildberries | ⛔ Search API 403 qaytaradi |
| Yandex Market | ⛔ Captcha |

Bloklangan saytlar uchun captcha yoki yopiq tokenlarni chetlab o'tish qilinmaydi. Ular uchun
hamkorlik API'si, rasmiy eksport fayli (CSV/XML feed) yoki brauzer orqali render qilish (Playwright) kerak.
Shuning uchun `seed_demo` buyrug'i 6 ta saytning hammasi uchun **demo narxlar** yaratadi (`is_demo=True`,
saytda "demo" deb ko'rsatiladi). Real ma'lumot to'planganda `seed_demo` ishlatmang yoki
`Offer.objects.filter(is_demo=True)` ni o'chiring — aks holda indeks demo narxlarni ham hisoblaydi.

Yangi sayt qo'shish: `prices/scrapers/sites.py` faylida `BaseScraper` dan meros olib, `search(term, limit)`
metodini yozing va `SCRAPERS` lug'atiga qo'shing.
