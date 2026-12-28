// Siteni yayınlayınca adresini buraya yaz (sonunda / olmadan)
const SITE = "https://kullaniciadin.github.io";
const MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast";

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin");
    // Google Sites'a gömülü kod googleusercontent.com adresinden çalışır
    const ok = origin === SITE || (origin || "").endsWith(".googleusercontent.com");
    const cors = {
      "Access-Control-Allow-Origin": origin || SITE,
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
    };
    if (!ok) return new Response("Yasak", { status: 403 });
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    if (request.method !== "POST") return new Response("POST gerekli", { status: 405, headers: cors });
    try {
      const { messages = [], games = "" } = await request.json();
      const history = messages.slice(-6)
        .filter(m => m.role === "user" || m.role === "assistant")
        .map(m => ({ role: m.role, content: String(m.content).slice(0, 500) }));
      const system = "Sen Elxo'sun, Elxora oyun rehberinin asistanısın. Sadece video oyunları hakkında konuş. " +
        "Kullanıcının dilinde kısa ve dürüst cevap ver, Markdown kullanma. Fiyat uydurma. " +
        "Sitede bulunan ilgili oyunlar: " + String(games).slice(0, 800);
      const res = await env.AI.run(MODEL, {
        messages: [{ role: "system", content: system }, ...history],
        max_tokens: 350,
      });
      return Response.json({ text: res.response }, { headers: cors });
    } catch (e) {
      console.log(e);
      return Response.json({ error: "ai" }, { status: 500, headers: cors });
    }
  },
};
