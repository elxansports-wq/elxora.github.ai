"""Steam'deki tüm oyunları games.json dosyasına yazar.
Anahtar: https://steamcommunity.com/dev/apikey  ->  STEAM_KEY ortam değişkeni."""
import json, os, urllib.parse, urllib.request

key = os.environ.get("STEAM_KEY")
if not key:
    raise SystemExit("STEAM_KEY tanımlı değil.")

games, last = [], 0
while True:
    q = urllib.parse.urlencode({"key": key, "include_games": "true", "include_dlc": "false",
                                "max_results": 50000, "last_appid": last})
    with urllib.request.urlopen("https://api.steampowered.com/IStoreService/GetAppList/v1/?" + q, timeout=60) as r:
        d = json.load(r)["response"]
    games += [[a["name"], "", "", a["appid"]] for a in d.get("apps", []) if a.get("name")]
    if not d.get("have_more_results"):
        break
    last = d["last_appid"]

if not games:
    raise SystemExit("Liste boş geldi, eski dosya korunuyor.")
with open("games.json", "w", encoding="utf-8") as f:
    json.dump(games, f, ensure_ascii=False, separators=(",", ":"))
print(len(games), "oyun yazıldı")
