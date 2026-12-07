# İzin & Talep Takip Uygulaması

Çalışan, yönetici ve İK rollerine sahip izin ve avans talebi takip uygulaması.

- **Backend:** FastAPI + PostgreSQL
- **Frontend:** React + Vite + TypeScript
- **Testler:** pytest, vitest, Playwright

## Çalıştırma

```bash
docker compose up --build
```

| Servis | Adres |
|---|---|
| Arayüz | http://localhost:3000 |
| API dokümantasyonu (Swagger) | http://localhost:8000/api/docs |
| PostgreSQL | `localhost:5433` |

Açılışta veritabanı migration'ları ve demo verisi otomatik yüklenir.

> Proje geliştirme aşamasındadır. Ayrıntılı kurulum, demo hesapları ve mimari bilgisi ilerleyen aşamalarda eklenecektir.

## Testler

| Katman | Komut |
|---|---|
| Backend (pytest, gerçek PostgreSQL) | `docker compose up -d db` → `cd backend && uv run pytest` |
| Frontend (vitest) | `cd frontend && npm test` |
| Uçtan uca (Playwright) | `docker compose up -d --build --wait` → `cd e2e && uv run playwright install chromium && uv run pytest` |

E2E testleri arayüz üzerinden üç akışı dener: iki adımlı izin onayı ve bakiye düşümü, gerekçeli avans reddi,
yetkisiz sayfa/API erişimi. Her çalıştırma kendi test kullanıcılarını oluşturur.

## Dokümanlar
- [docs/SPEC.md](docs/SPEC.md): İş kuralları ve gereksinimler
- [docs/PLAN.md](docs/PLAN.md): Uygulama planı
- [CLAUDE.md](CLAUDE.md): AI kodlama ajanı talimatları
