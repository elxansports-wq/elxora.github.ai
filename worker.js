// Cloudflare Worker: Steam mağazasının tamamında canlı arama (Türkiye fiyatı).
// Yayınladıktan sonra adresini index.html içindeki SEARCH_URL'e yaz.
export default {
  async fetch(req) {
    const headers = {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*", // istersen kendi alan adınla sınırla
      "Cache-Control": "public, max-age=600",
    };
    const ids = (new URL(req.url).searchParams.get("ids") || "").split(",").filter(x => /^\d+$/.test(x)).slice(0, 60);
    if (ids.length) {
      const r = await fetch(`https://store.steampowered.com/api/appdetails?appids=${ids.join(",")}&filters=price_overview&cc=tr`);
      if (!r.ok) return new Response('{"error":"steam"}', { status: 502, headers });
      const out = {};
      for (const [id, v] of Object.entries(await r.json())) {
        const p = v.data?.price_overview;
        if (p) out[id] = { cur: p.currency, old: p.initial / 100, new: p.final / 100 };
      }
      return new Response(JSON.stringify(out), { headers });
    }
    const q = (new URL(req.url).searchParams.get("q") || "").trim().slice(0, 80);
    if (q.length < 2) return new Response('{"items":[]}', { headers });
    const r = await fetch(`https://store.steampowered.com/api/storesearch/?term=${encodeURIComponent(q)}&cc=tr&l=turkish`);
    if (!r.ok) return new Response('{"error":"steam"}', { status: 502, headers });
    const items = ((await r.json()).items || []).filter(g => g.type === "app").slice(0, 6).map(g => {
      const p = g.price;
      const pct = p && p.initial > p.final ? Math.round(100 - (100 * p.final) / p.initial) : 0;
      return {
        name: g.name, store: "Steam", cur: p?.currency || "USD",
        old: p ? p.initial / 100 : 0, new: p ? p.final / 100 : 0,
        deal: pct ? `-${pct}%` : "",
        url: `https://store.steampowered.com/app/${g.id}`,
        img: `https://cdn.cloudflare.steamstatic.com/steam/apps/${g.id}/header.jpg`,
      };
    });
    return new Response(JSON.stringify({ items }), { headers });
  },
};
