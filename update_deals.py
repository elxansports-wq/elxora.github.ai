import json, re, time, urllib.request, datetime as dt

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
                                "ends": o["endDate"], "cur": g["price"]["totalPrice"]["currencyCode"], "new": 0, "old": g["price"]["totalPrice"]["originalPrice"]/100, "img": next((k["url"] for k in g["keyImages"] if k["type"]=="OfferImageWide"),""), "url": "https://store.epicgames.com/free-games"})
    return out

def steam():
    d = get("https://store.steampowered.com/api/featuredcategories?cc=tr&l=turkish")
    out, seen = [], set()
    top = {x["id"] for x in d.get("top_sellers", {}).get("items", [])}
    for g in d["specials"]["items"]:
        if g["id"] in seen or not g.get("discount_percent"):
            continue
        seen.add(g["id"])
        end = g.get("discount_expiration")
        out.append({"cur": g.get("currency", "USD"), "old": (g.get("original_price") or 0)/100, "new": (g.get("final_price") or 0)/100, "img": g.get("header_image",""), "top": g["id"] in top, "name": g["name"], "store": "Steam", "deal": f'-{g["discount_percent"]}%',
                    "ends": dt.datetime.fromtimestamp(end, dt.timezone.utc).isoformat() if end else "",
                    "url": f'https://store.steampowered.com/app/{g["id"]}'})
    out.sort(key=lambda x: int(x["deal"][1:-1]), reverse=True)
    return out[:24]

def epic_next():
    d = get("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=tr&country=TR&allowCountries=TR")
    c = [{"name": g["title"], "starts": o["startDate"]}
         for g in d["data"]["Catalog"]["searchStore"]["elements"]
         for gr in (g.get("promotions") or {}).get("upcomingPromotionalOffers") or []
         for o in gr["promotionalOffers"] if o["discountSetting"]["discountPercentage"] == 0]
    return min(c, key=lambda x: x["starts"]) if c else None

def metin(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html or "").split())[:400]

def gecmis_ekle(items):
    """Fiyatları gecmis.json içinde biriktirir; yalnızca değişince yeni kayıt ekler."""
    try:
        with open("gecmis.json", encoding="utf-8") as f:
            g = json.load(f)
    except FileNotFoundError:
        g = {}
    bugun = dt.date.today().isoformat()
    for x in items:
        if x["deal"] == "free":
            continue
        h = g.setdefault(x["url"], [[bugun, x["old"]]])
        if h[-1][1] != x["new"]:
            h.append([bugun, x["new"]])
        x["history"] = h[-60:]
    with open("gecmis.json", "w", encoding="utf-8") as f:
        json.dump(g, f, separators=(",", ":"))

def enrich(items):
    """Steam oyunlarına Türkçe dil, co-op ve olumlu yorum yüzdesi ekler."""
    for x in items:
        if x["store"] != "Steam":
            continue
        appid = x["url"].rsplit("/", 1)[-1]
        try:
            info = get(f"https://store.steampowered.com/api/appdetails?appids={appid}&cc=tr&l=english")[appid]["data"]
            x["tr"] = "Turkish" in info.get("supported_languages", "")
            x["publisher"] = ", ".join(info.get("publishers", []))
            req = info.get("pc_requirements") or {}
            if isinstance(req, dict):
                x["min"], x["rec"] = metin(req.get("minimum")), metin(req.get("recommended"))
            x["coop"] = any(c["id"] in (9, 38, 39) for c in info.get("categories", []))
            r = get(f"https://store.steampowered.com/appreviews/{appid}?json=1&language=all&purchase_type=all&num_per_page=0")["query_summary"]
            if r.get("total_reviews"):
                x["pct"] = round(100 * r["total_positive"] / r["total_reviews"])
        except Exception as e:
            print("ayrıntı alınamadı:", appid, e)
        time.sleep(1.5)

items = []
for source in (epic, steam):
    try:
        items += source()
    except Exception as e:
        print(source.__name__, "alınamadı:", e)

try:
    nxt = epic_next()
except Exception:
    nxt = None

if not items:
    raise SystemExit("Hiç fırsat alınamadı, eski liste korunuyor.")

enrich(items)
gecmis_ekle(items)

with open("deals.json", "w", encoding="utf-8") as f:
    json.dump({"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "items": items, "next": nxt}, f, ensure_ascii=False, indent=1)
print(len(items), "fırsat yazıldı")
