// Cloudflare Worker: Telegram hatırlatma botu.
// Gerekli: KV bağlantısı "KV", gizli değişkenler BOT_TOKEN ve SECRET, Cron "*/5 * * * *".
// Webhook: https://api.telegram.org/bot<TOKEN>/setWebhook?url=<WORKER_ADRESI>&secret_token=<SECRET>
const gonder = (env, chat_id, text) => fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id, text }),
});
const tarih = t => new Date(t * 1000).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul" });

export default {
  async fetch(req, env) {
    if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.SECRET) return new Response("yok", { status: 403 });
    const m = (await req.json()).message;
    const t = Number(/^\/start (\d{10})$/.exec(m?.text || "")?.[1]);
    if (!m) return new Response("ok");
    if (t * 1000 > Date.now()) {
      await env.KV.put(`r:${t}:${m.chat.id}`, "1");
      await gonder(env, m.chat.id, `✅ Hatırlatma kuruldu: ${tarih(t)}. 2 saat kala yazacağım.`);
    } else await gonder(env, m.chat.id, "Hatırlatma kurmak için sitedeki 🔔 butonuna bas.");
    return new Response("ok");
  },
  async scheduled(event, env) {
    const { keys } = await env.KV.list({ prefix: "r:" });
    for (const { name } of keys) {
      const [, t, chat] = name.split(":");
      if (t * 1000 - 7200000 > Date.now()) continue;
      await gonder(env, chat, `🔔 Elxora hatırlatması: ${tarih(t)}\nhttps://elxora.site`);
      await env.KV.delete(name);
    }
  },
};
