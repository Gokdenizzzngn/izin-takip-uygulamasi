# CLAUDE.md — İzin & Talep Takip Uygulaması

Bu dosya, bu repoda çalışan AI kodlama ajanı için kalıcı talimatlardır.
İş kuralları için **tek doğru kaynak** `docs/SPEC.md`, görev sırası için `docs/PLAN.md`'dir.
SPEC'te olmayan bir iş kuralını uydurma; belirsizlik varsa sor veya SPEC'e "Açık soru" olarak ekle.

## Proje özeti
Çalışan / Yönetici / İK rollerine sahip izin ve avans talebi takip uygulaması.
Çalışan talep oluşturur, yöneticisi onaylar/reddeder, kalan izin hakkı hesaplanır,
yönetici paneli ekip taleplerini gösterir. Tüm sistem `docker compose up` ile tek adımda ayağa kalkar.

## Teknoloji yığını
| Katman | Seçim |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2 |
| Paket yönetimi (Python) | `uv` (`pyproject.toml` + `uv.lock`) |
| Veritabanı | PostgreSQL 16 |
| Kimlik doğrulama | JWT (Bearer), bcrypt ile parola hash'i |
| Frontend | React 19 + Vite + TypeScript, React Router, TanStack Query; Docker'da nginx ile servis edilir |
| Birim testleri | Backend: `pytest` (gerçek PostgreSQL test DB'si) · Frontend: `vitest` + Testing Library |
| E2E testleri | Playwright (Python, `pytest-playwright`), çalışan compose stack'ine karşı |
| Lint/format | Backend: `ruff` · Frontend: `oxlint` + `prettier` |

## Klasör yapısı
```
backend/        FastAPI uygulaması (app/), alembic/, tests/
frontend/       React + Vite uygulaması
e2e/            Playwright uçtan uca testleri
docs/           SPEC.md, PLAN.md, görev metni, ajan kayıtları
docker-compose.yml
```

## Komutlar
> Bu bölüm iskelet kuruldukça güncellenir. Komut değiştirirsen burayı da güncelle.

- Tüm sistem: `docker compose up --build` → arayüz http://localhost:3000, API http://localhost:8000/api/docs
- Temiz başlangıç: `docker compose down -v && docker compose up --build`
- Backend container'ı açılışta `alembic upgrade head` + idempotent seed çalıştırır (`backend/entrypoint.sh`).
- Backend testleri: `docker compose up -d db` sonrası `cd backend && uv run pytest`
  (host'ta 5433 portundaki DB'de `izin_takip_test` veritabanını her oturumda sıfırdan kurar)
- Backend lint: `cd backend && uv run ruff format . && uv run ruff check .`
- Domain mutasyon kontrolü: `cd backend && uv run python scripts/mutation_check.py` (domain kuralı
  değiştirince/eklerken çalıştır; hayatta kalan mutant = eksik test). Yeni kurala yeni mutant ekle.
- Migration üretme: modeli değiştir → `cd backend && uv run alembic revision --autogenerate -m "..."`
  → üretilen dosyayı **oku ve doğrula** → `uv run alembic upgrade head`
- Frontend testleri: `cd frontend && npm test` · lint: `npm run lint` · format: `npm run format`
- **Frontend doğrulaması = `npm test && npm run lint && npm run build`.** Vitest tip kontrolü yapmaz;
  tip hataları sadece `build` içindeki `tsc -b` ile yakalanır.
- Frontend dev sunucusu: `cd frontend && npm run dev` (`/api` → `localhost:8000` proxy)
- E2E testleri: `docker compose up -d --build --wait` sonrası `cd e2e && uv run pytest`
  (ilk sefer: `uv run playwright install chromium`; lint: `uv run ruff format . && uv run ruff check .`).
  Testler her çalıştırmada kendi yönetici+çalışanını İK API'siyle oluşturur (benzersiz e-posta), sonunda
  pasifleştirir; demo verisine dayanmaz ama stack DB'sine yazar → temiz demo için `down -v`.
  Hata durumunda iz/ekran görüntüsü `e2e/test-results/` altında (`uv run playwright show-trace <zip>`).
  **Frontend/backend değişikliğinden sonra imajı yeniden kur** (`--build`), yoksa E2E eski kodu test eder.

## Kodlama kuralları
- **Dil:** Kod, değişken, fonksiyon, commit mesajı İngilizce. Kullanıcıya görünen arayüz metinleri Türkçe.
- **İş mantığı saf fonksiyonlarda:** İzin günü / kalan hak hesaplama gibi kurallar `backend/app/domain/`
  altında DB'den bağımsız saf fonksiyonlar olarak yazılır; route'lar ince kalır.
- **Yetkilendirme backend'de zorunlu:** Rol kontrolü sadece arayüzde gizlemeyle yapılmaz; her endpoint
  rolü ve kaynak sahipliğini (örn. yönetici sadece kendi ekibi) sunucu tarafında doğrular.
- **Para ve tarih:** Avans tutarı `Decimal`/`NUMERIC(12,2)`; tarihler `date`, zaman damgaları UTC `timestamptz`.
- **Şema değişikliği = Alembic migration.** `create_all` üretimde kullanılmaz.
- Gizli bilgi (parola, JWT secret) koda gömülmez; `.env` (git'e girmez) + `.env.example` (girer).

## Çalışma şekli (ajan için zorunlu)
1. **Önce plan:** Kayda değer her iş için önce kısa plan yaz, sonra uygula.
2. **Doğrulamadan "bitti" deme:** Her değişiklikten sonra ilgili testleri **çalıştır** ve sonucunu raporla.
   Test yazılamıyorsa/çalıştırılamıyorsa bunu açıkça söyle.
3. **Testler gerçekten bir şey doğrulamalı:** Sadece "200 döndü" kontrolü yetmez; durum değişikliği,
   bakiye düşümü, yetkisiz erişimde 403 gibi davranışları assert et. Yeni iş kuralı = yeni test.
4. **Küçük, anlamlı commitler:** Her mantıksal adım ayrı commit. Kırık testle commit atma.
5. **Docker'ı erken ve sık doğrula:** Compose/Dockerfile değişikliğinden sonra `docker compose up --build`
   ile sistemin ayağa kalktığını kontrol et.
6. SPEC ile kod arasında çelişki görürsen kodu SPEC'e uydur ya da çelişkiyi bildir; sessizce sapma.

## Ortam notları
- Geliştirme makinesi Windows 11; shell script'ler LF satır sonuyla kalmalı (`.gitattributes` ayarlı).
- Klasör adı Türkçe karakter içerdiği için compose proje adı `docker-compose.yml` içinde
  `name: izin-takip` ile sabitlenir.
- Compose DB'si host'ta **5433** portunda (makinede yerel PostgreSQL kurulu, 5432 ile çakışmasın).
- Docker Desktop kullanıcı dizinine kurulu; yeni açılmış shell'de `docker` PATH'te olmayabilir:
  `C:\Users\<kullanıcı>\AppData\Local\Programs\DockerDesktop\resources\bin`.
- SQLAlchemy `Enum(native_enum=False)` için `create_constraint=True` şart; yoksa DB'de CHECK oluşmaz.
- **Windows'ta yerel `uvicorn --workers N` kullanma:** ana süreç öldürülünce worker'lar öksüz kalıp portu
  dinlemeye devam ediyor ve istekleri ESKİ kodla cevaplıyor (bir deneyi bu yüzden geçersiz sonuçla
  tekrarlamak gerekti). Tek süreç yeterli; durdururken komut satırına göre öldür ve portun boş olduğunu doğrula.
- Eşzamanlılık: bakiyeyi etkileyen yazımlar (talep oluşturma, son onay) talep sahibinin `users` satırını
  `FOR UPDATE` ile kilitler (`services/requests.py: lock_user`). Kaldırılırsa çift rezervasyon olur
  (deneyle doğrulandı: kilitsiz 10/10 turda bakiye aşıldı, kilitli 0/10).
