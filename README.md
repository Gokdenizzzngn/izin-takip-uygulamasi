# İzin & Talep Takip Uygulaması

Çalışan, yönetici ve İK rollerine sahip izin ve avans talebi takip uygulaması. Çalışan talep oluşturur, talep
önce yöneticisinin ön onayından, sonra İK'nın son onayından geçer. Kalan izin hakkı kıdeme göre hesaplanır,
yönetici paneli ekibin taleplerini ve bakiyelerini gösterir.

- **Backend:** Python 3.12 · FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL 16
- **Frontend:** React 19 · Vite · TypeScript · TanStack Query (Docker'da nginx ile)
- **Testler:** pytest (gerçek PostgreSQL), vitest, Playwright (E2E)

## Çalıştırma

Gereken tek şey Docker (Compose v2):

```bash
docker compose up --build
```

| Servis | Adres |
|---|---|
| Arayüz | http://localhost:3000 |
| API dokümantasyonu (Swagger) | http://localhost:8000/api/docs |
| PostgreSQL | `localhost:5433` (5432'deki yerel kurulumlarla çakışmasın diye) |

Açılışta migration'lar ve demo verisi otomatik yüklenir (tekrar çalıştırmak veriyi çoğaltmaz).
Temiz başlangıç için: `docker compose down -v && docker compose up --build`.

`.env` dosyası gerekmez: Compose, `.env.example` içindeki **yalnızca geliştirme amaçlı** değerleri kullanır.
Değiştirmek için `cp .env.example .env` yapıp düzenleyin. Üretimde `JWT_SECRET` mutlaka uzun ve rastgele
olmalıdır. Uygulama secret'sız açılmaz; geliştirme değeriyle açılırsa günlüğe uyarı yazar.

### Demo hesapları

Tüm demo hesaplarının parolası `.env.example` içindeki `SEED_PASSWORD` değeridir: **`Demo123!`**

| Rol | E-posta | Ad | Not (kıdem Aralık 2026 itibarıyla) |
|---|---|---|---|
| İK | `ik@example.com` | Ayşe Yılmaz | Son onay, kullanıcı/tatil/bakiye yönetimi |
| İK | `ik2@example.com` | Burak Koç | İK'nın kendi talebine diğer İK karar verir |
| Yönetici | `yonetici1@example.com` | Mehmet Kaya | Ali ve Elif'in yöneticisi |
| Yönetici | `yonetici2@example.com` | Zeynep Demir | Can ve Deniz'in yöneticisi |
| Çalışan | `calisan1@example.com` | Ali Çelik | 3 yıl kıdem |
| Çalışan | `calisan2@example.com` | Elif Şahin | 6 yıl kıdem (20 gün/yıl kademesi) |
| Çalışan | `calisan3@example.com` | Can Arslan | 16 yıl kıdem (26 gün/yıl kademesi) |
| Çalışan | `calisan4@example.com` | Deniz Aydın | 1 yılı dolmamış (henüz hak edişi yok) |

Seed, bugünün tarihine göre her durumdan örnek talep oluşturur (yönetici/İK onayı bekleyen, onaylı, reddedilmiş).

## Temel iş kuralları

Ayrıntılar ve gerekçeler: [docs/SPEC.md](docs/SPEC.md). Özet:

- **İki adımlı onay:** Yönetici ön onay → İK son onay (izin ve avans). Yöneticisi olmayanın talebi doğrudan
  İK'ya gider. Kimse kendi talebine karar veremez. Red için gerekçe zorunludur.
- **Gün sayımı:** Hafta sonu ve resmi tatiller sayılmaz; iş günü sunucuda hesaplanıp talebe yazılır.
- **Hak ediş (4857 s. İş Kanunu md. 53):** tamamlanan her hizmet yılı için 1–5. yıl 14, 6–14. yıl 20,
  15+ yıl 26 gün. Kullanılmayan izin devreder.
- **Bakiye:** `kalan = hak edilen + İK düzeltmesi − kullanılan`; `kullanılabilir = kalan − onay bekleyen`.
  Yalnızca yıllık izin bakiyeden düşer (mazeret ve ücretsiz izin düşmez).
- **İptal:** Bekleyen her talep iptal edilebilir. Onaylı izin başlangıcından bir önceki güne kadar iptal
  edilebilir (günler geri döner). Onaylı avans iptal edilemez.
- **Avans:** 0 < tutar ≤ 100.000,00 TL, aynı anda en fazla bir bekleyen avans.

## Mimari

```
frontend (nginx :3000) ── /api ──► backend (FastAPI :8000) ──► PostgreSQL (:5433)
```

- **`backend/app/domain/`:** İş kuralları saf fonksiyonlar olarak burada (iş günü, hak ediş, bakiye, onay
  akışı, talep doğrulamaları). Veritabanı veya web çerçevesine bağımlı değil; bunu bir mimari testi denetler.
- **`backend/app/services/`:** Domain kurallarını veritabanıyla birleştirir (kilitler, sorgular).
- **`backend/app/routers/`:** İnce HTTP katmanı. Yetki her uçta sunucuda kontrol edilir. Hatalar tek tip gövdeyle
  döner: `{"detail": {"code", "message"}}`, `403` yetki yok, `409` durum/çakışma, `422` iş kuralı.
- **Eşzamanlılık:** Bakiyeyi etkileyen yazımlar (talep oluşturma, son onay, bakiye düzeltmesi) talep sahibinin
  satırını `SELECT … FOR UPDATE` ile kilitler. Böylece aynı anda iki istek bakiyeyi aşamaz.
- **Arayüz:** Onay ve iptal butonları API'nin döndüğü `actions` alanına göre gösterilir, kurallar istemcide
  tekrarlanmaz. Hata mesajları API'den Türkçe gelir.

## Testler

| Katman | Komut | Kapsam |
|---|---|---|
| Backend (pytest) | `docker compose up -d db` → `cd backend && uv run pytest` | Domain birim testleri + gerçek PostgreSQL'e karşı API testleri |
| Mutasyon kontrolü | `cd backend && uv run python scripts/mutation_check.py` | Kurallara bilinçli hata enjekte eder; testlerin yakalaması beklenir |
| Frontend (vitest) | `cd frontend && npm ci && npm test` | Formlar, onay/red, yetkiye göre butonlar, paneller |
| Uçtan uca (Playwright) | `docker compose up -d --build --wait` → `cd e2e && uv run playwright install chromium && uv run pytest` | İki adımlı onay + bakiye, gerekçeli red, yetkisiz erişim |

Backend testleri her oturumda ayrı bir test veritabanını (`izin_takip_test`) migration'larla sıfırdan kurar.
E2E testleri kendi kullanıcılarını oluşturduğu için demo verisinden bağımsızdır, ama çalışan stack'in
veritabanına yazar (temiz demo için `down -v`). Python araçları için [uv](https://docs.astral.sh/uv/), frontend
için Node 22+ gerekir (Docker imajı ve geliştirme Node 24 ile).

Her SPEC kuralının hangi testle doğrulandığı: [docs/IZLENEBILIRLIK.md](docs/IZLENEBILIRLIK.md).

## Kapsam dışı / bilinen sınırlar

Yarım gün/saatlik izin, e-posta bildirimi, bordro entegrasyonu, avans geri ödeme takibi ve dosya eki kapsam
dışıdır (SPEC §1). Token basitlik için `localStorage`'da tutulur; üretimde httpOnly cookie tercih edilmelidir.

## Dokümanlar

- [docs/GOREV.txt](docs/GOREV.txt): Görev metni
- [docs/SPEC.md](docs/SPEC.md): İş kuralları ve varsayımlar ([K] kullanıcı kararı, [V] ajan varsayımı)
- [docs/PLAN.md](docs/PLAN.md): Aşamalı uygulama planı ve her aşamanın sonucu
- [docs/IZLENEBILIRLIK.md](docs/IZLENEBILIRLIK.md): SPEC ↔ test eşlemesi
- [docs/AGENT_LOGS.md](docs/AGENT_LOGS.md): Ajan oturum kayıtları (promptlar birebir, ajan tarafı özet)
- [CLAUDE.md](CLAUDE.md): AI kodlama ajanı talimatları
