# Run ONCE (needs internet):  python download_images.py
# Downloads a real photo for every product from Wikipedia and saves it in assets/products/
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
from db import fetch_df

OUT = Path(__file__).parent / "assets" / "products"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "SmartAIMallStudentProject/1.0 (learning project)"}

TITLES = {  # product name -> Wikipedia article name
    "Bread": "Bread", "Butter": "Butter", "Milk 1L": "Milk", "Rice 5kg": "Rice", "Cooking Oil 1L": "Cooking oil",
    "Sugar 1kg": "Sugar", "Biscuits": "Biscuit", "Chips": "Potato chip", "Chocolate": "Chocolate",
    "Cold Drink": "Soft drink", "Juice": "Juice", "Packaged Water": "Bottled water", "Tea Powder": "Tea",
    "T-Shirt": "T-shirt", "Jeans": "Jeans", "Kurta": "Kurta", "Saree": "Sari", "Jacket": "Jacket",
    "Headphones": "Headphones", "Phone Charger": "Battery charger", "Power Bank": "Power bank",
    "Smart Watch": "Smartwatch", "Shampoo": "Shampoo", "Soap": "Soap", "Toothpaste": "Toothpaste",
    "Face Cream": "Moisturizer", "Notebook": "Notebook", "Pen Pack": "Pen", "Water Bottle": "Water bottle",
    "Lunch Box": "Lunchbox",
}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25)


def find_thumb(title):
    base = "https://en.wikipedia.org/w/api.php?format=json&prop=pageimages&piprop=thumbnail&pithumbsize=500&"
    for q in (base + "action=query&redirects=1&titles=" + urllib.parse.quote(title),
              base + "action=query&generator=search&gsrlimit=3&gsrsearch=" + urllib.parse.quote(title)):
        pages = json.load(get(q)).get("query", {}).get("pages", {})
        for p in sorted(pages.values(), key=lambda x: x.get("index", 0)):
            if "thumbnail" in p:
                return p["thumbnail"]["source"]
    return None


names = fetch_df("SELECT name FROM products ORDER BY name")["name"].tolist()
ok = 0
for n in names:
    if any((OUT / f"{slug(n)}.{e}").exists() for e in ("png", "jpg", "jpeg", "webp")):
        print(f"skip   {n} (already has image)")
        continue
    try:
        url = find_thumb(TITLES.get(n, n))
        if not url:
            print(f"none   {n}")
            continue
        resp = get(url)
        ctype = resp.headers.get("Content-Type", "")
        ext = "png" if "png" in ctype else "webp" if "webp" in ctype else "jpg"
        (OUT / f"{slug(n)}.{ext}").write_bytes(resp.read())
        ok += 1
        print(f"saved  {n}")
    except Exception as e:
        print(f"failed {n}: {e}")
    time.sleep(0.6)
print(f"\nDone. {ok} new image(s). Products without image show an emoji picture.")