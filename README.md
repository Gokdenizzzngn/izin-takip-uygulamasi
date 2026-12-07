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

## Dokümanlar
- [docs/SPEC.md](docs/SPEC.md): İş kuralları ve gereksinimler
- [docs/PLAN.md](docs/PLAN.md): Uygulama planı
- [CLAUDE.md](CLAUDE.md): AI kodlama ajanı talimatları
