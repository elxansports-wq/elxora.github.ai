import json, re, time, urllib.request, datetime as dt
from html import unescape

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
    return out

def steam_bedava():
    """Süreli olarak bedava verilen (%100 indirimli) Steam oyunları."""
    d = get("https://store.steampowered.com/search/results/?maxprice=free&specials=1&cc=tr&l=turkish&json=1")
    out = []
    for g in d.get("items", []):
        m = re.search(r"/apps/(\d+)/", g.get("logo", ""))
        if m:
            i = m.group(1)
            out.append({"name": g["name"], "store": "Steam", "deal": "free", "ends": "", "cur": "TRY", "old": 0, "new": 0,
                        "img": f"https://cdn.cloudflare.steamstatic.com/steam/apps/{i}/header.jpg",
                        "url": f"https://store.steampowered.com/app/{i}"})
    return out

def steam_hepsi(limit=500):
    """İndirimdeki Steam oyunları, en çok satandan başlayarak."""
    out = []
    for start in range(0, limit, 100):
        d = get(f"https://store.steampowered.com/search/results/?specials=1&filter=topsellers&cc=tr&l=turkish&start={start}&count=100&infinite=1")
        rows = re.findall(r'<a [^>]*data-ds-appid="(\d+)".*?</a>', d.get("results_html", ""), re.S)
        blocks = re.findall(r'<a [^>]*data-ds-appid="\d+".*?</a>', d.get("results_html", ""), re.S)
        for appid, html in zip(rows, blocks):
            t = re.search(r'class="title">(.*?)</span>', html, re.S)
            p = re.search(r'data-price-final="(\d+)"', html)
            pct = re.search(r'data-discount="(\d+)"', html)
            if not (t and p and pct) or not 0 < int(pct[1]) < 100:
                continue
            new = int(p[1]) / 100
            out.append({"name": unescape(t[1]), "store": "Steam", "deal": f"-{pct[1]}%", "ends": "", "cur": "USD",
                        "old": round(new * 100 / (100 - int(pct[1])), 2), "new": new,
                        "img": f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
                        "url": f"https://store.steampowered.com/app/{appid}"})
        time.sleep(1.5)
    return out

def epic_indirim(pages=4):
    """Epic'te indirimdeki oyunlar (CheapShark, ABD fiyatı)."""
    out = []
    for page in range(pages):
        rows = get(f"https://www.cheapshark.com/api/1.0/deals?storeID=25&onSale=1&pageSize=60&pageNumber={page}")
        for g in rows:
            old, new = float(g["normalPrice"]), float(g["salePrice"])
            if old > 0:
                out.append({"name": g["title"], "store": "Epic Games", "deal": "free" if new == 0 else f"-{round(float(g['savings']))}%",
                            "ends": "", "cur": "USD", "old": old, "new": new, "img": g.get("thumb", ""),
                            "url": "https://www.cheapshark.com/redirect?dealID=" + g["dealID"]})
        if len(rows) < 60:
            break
        time.sleep(1)
    return out

def epic_upcoming():
    d = get("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=tr&country=TR&allowCountries=TR")
    c = [{"name": g["title"], "starts": o["startDate"]}
         for g in d["data"]["Catalog"]["searchStore"]["elements"]
         for gr in (g.get("promotions") or {}).get("upcomingPromotionalOffers") or []
         for o in gr["promotionalOffers"] if o["discountSetting"]["discountPercentage"] == 0]
    return sorted(c, key=lambda x: x["starts"])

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
    for x in [i for i in items if i["store"] == "Steam"][:40]:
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
for source in (epic, steam_bedava, steam, steam_hepsi, epic_indirim):
    try:
        var = {(x["store"], x["name"].lower()) for x in items}
        items += [x for x in source() if (x["store"], x["name"].lower()) not in var]
    except Exception as e:
        print(source.__name__, "alınamadı:", e)

try:
    upcoming = epic_upcoming()
except Exception:
    upcoming = []
nxt = upcoming[0] if upcoming else None

if not items:
    raise SystemExit("Hiç fırsat alınamadı, eski liste korunuyor.")

enrich(items)
gecmis_ekle(items)

with open("deals.json", "w", encoding="utf-8") as f:
    json.dump({"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "items": items, "next": nxt, "upcoming": upcoming}, f, ensure_ascii=False, indent=1)
print(len(items), "fırsat yazıldı")
