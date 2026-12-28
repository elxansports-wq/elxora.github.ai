import json, urllib.request, datetime as dt

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def epic():
    d = get("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=tr&country=TR&allowCountries=TR")
    now = dt.datetime.now(dt.timezone.utc)
    out = []
    for g in d["data"]["Catalog"]["searchStore"]["elements"]:
        for group in (g.get("promotions") or {}).get("promotionalOffers") or []:
            for o in group["promotionalOffers"]:
                start = dt.datetime.fromisoformat(o["startDate"].replace("Z", "+00:00"))
                end = dt.datetime.fromisoformat(o["endDate"].replace("Z", "+00:00"))
                if o["discountSetting"]["discountPercentage"] == 0 and start <= now < end:
                    out.append({"name": g["title"], "store": "Epic Games", "deal": "free",
                                "ends": o["endDate"], "url": "https://store.epicgames.com/free-games"})
    return out

def steam():
    d = get("https://store.steampowered.com/api/featuredcategories?cc=tr&l=turkish")
    out, seen = [], set()
    for g in d["specials"]["items"]:
        if g["id"] in seen or not g.get("discount_percent"):
            continue
        seen.add(g["id"])
        end = g.get("discount_expiration")
        out.append({"name": g["name"], "store": "Steam", "deal": f'-{g["discount_percent"]}%',
                    "ends": dt.datetime.fromtimestamp(end, dt.timezone.utc).isoformat() if end else "",
                    "url": f'https://store.steampowered.com/app/{g["id"]}'})
    out.sort(key=lambda x: int(x["deal"][1:-1]), reverse=True)
    return out[:9]

items = []
for source in (epic, steam):
    try:
        items += source()
    except Exception as e:
        print(source.__name__, "alınamadı:", e)

if not items:
    raise SystemExit("Hiç fırsat alınamadı, eski liste korunuyor.")

with open("deals.json", "w", encoding="utf-8") as f:
    json.dump({"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "items": items}, f, ensure_ascii=False, indent=1)
print(len(items), "fırsat yazıldı")
