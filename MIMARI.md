# Elxora mimarisi

## Kararlar
1. Tek dosya (`index.html`), derleme adımı yok; hash ile yönlendirme.
2. Tek `card()` bileşeni hem Fırsatlar hem Asistan'da kullanılıyor.
3. Tek durum nesnesi `S`; takip, oy, kayıt ve paylaşımlar localStorage'da.
4. `deals.json` varsa gerçek veri, yoksa etiketli MOCK veri.
5. Dış servisler boş ayarlarla geliyor: AI_URL, TG_URL, DISCORD_URL, PAY_URL, MAIL.

## Bileşen ağacı
- Kabuk: Header (Logo, Nav, Dil, Telegram, Profil), Footer, Toast, ProfilDialog
  - Fırsatlar: Arama (X, öneriler, Elxo'ya Sor), DurumBandı, Çipler, KartGridi (Skeleton, Boş durum, OyunKartı)
  - Asistan: FiltrePaneli (Platform, Bütçe, Sistem, Özellikler, Komutlar), Sohbet (Mesaj, OyunKartı, GirişÇubuğu)
  - Fiyatlandırma: DönemSeçici, PlanKartı x3, SSS
  - Takvim: GeriSayım, AyGezgini, Görünüm (Aylık/Haftalık/Liste), GünDetayı, YaklaşanPaneli
  - Topluluk: Kategoriler, Kurallar, Akış (Sıralama, Paylaşım, Gönderi), Merkezler, Liderlik, Etkinlik

## State
| Alan | Kullanıldığı yer |
|---|---|
| deals, next, updated, demo, loading, games | veri |
| chip, q | Fırsatlar |
| chat, busy, F (store, max, sys, tr, coop, low, free) | Asistan |
| yearly | Fiyatlandırma |
| view, month | Takvim |
| cat, sort, posts, votes, saved | Topluluk |
| follow | kartlar ve profil |
