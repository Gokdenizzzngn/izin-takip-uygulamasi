# PLAN — Uygulama Planı

> İş kuralları: [SPEC.md](SPEC.md). Her aşama bitiminde **DoD (Definition of Done)** maddeleri
> çalıştırılıp doğrulanmadan sonraki aşamaya geçilmez. Durum: ☐ yapılacak · ◐ devam · ☑ tamam

## Aşama 0 — Hazırlık ☑
- ☑ git init, public GitHub repo, `.gitignore` / `.gitattributes` / `.editorconfig`
- ☑ `CLAUDE.md` (yığın, kurallar, doğrulama zorunlulukları)

## Aşama 1 — Spesifikasyon ve plan ☑
- ☑ `docs/SPEC.md` (roller, veri modeli, durum akışı, hak ediş, API, test stratejisi)
- ☑ `docs/PLAN.md` (bu dosya)
- ☑ **DoD:** Kullanıcı SPEC'teki [V] varsayımlarını gözden geçirdi → SPEC v1.1 (iki adımlı onay, onaylı izin iptali).

## Aşama 2 — Altyapı iskeleti ☑
1. ☑ `backend/`: uv projesi, FastAPI app factory, ayarlar (`pydantic-settings`), `/api/health` (DB kontrollü)
2. ☑ SQLAlchemy modelleri + ilk Alembic migration (SPEC §3'teki tüm tablolar, enum CHECK constraint'leri)
3. ☑ Seed script'i (idempotent): kullanıcılar, 2026–2027 tatilleri; örnek talepler Aşama 5'te eklendi
   (iş günü hesabı Aşama 4'te yazılacak; seed'de elle gün sayısı yazıp domain mantığını kopyalamamak için)
4. ☑ `frontend/`: Vite + React 19 + TS, router, React Query, API istemcisi, health gösteren ana sayfa
5. ☑ Dockerfile'lar + `docker-compose.yml` (`name: izin-takip`; db healthcheck → backend migrate+seed → nginx)
6. ☑ pytest altyapısı: ayrı test DB'si, migration'larla şema, transaction rollback fixture'ı, `TestClient`
- **DoD:** `docker compose down -v && docker compose up --build` → frontend açılıyor, `/api/health` 200,
  DB'de seed kullanıcıları var; `uv run pytest` (smoke test) ve `ruff` yeşil.
- **Commitler:** backend iskeleti · modeller+migration · seed · frontend iskeleti · docker compose

## Aşama 3 — Kimlik doğrulama ve yetki ☑
1. ☑ bcrypt parola hash'i, JWT üretme/çözme, `POST /auth/login`, `GET /auth/me`
2. ☑ `get_current_user`, `require_roles(...)` bağımlılıkları; pasif kullanıcı girişi engeli; tek tip hata gövdesi
3. ☑ Frontend: login sayfası, token saklama (localStorage), korumalı route'lar, role göre menü, 401'de otomatik çıkış
- **Testler:** ☑ backend 20 (yanlış parola, pasif kullanıcı, süresi dolmuş/sahte token, sonradan pasifleştirme,
  rol matrisi) · ☑ frontend 17 (rol menüleri, URL ile yetkisiz sayfa, login hata/yönlendirme, 401 → çıkış)
- **DoD:** ☑ pytest + vitest + lint + build yeşil; compose stack'inde 3 rolle nginx üzerinden giriş doğrulandı (curl).
  Gerçek tarayıcı doğrulaması Aşama 7 (Playwright) ile yapılacak.

## Aşama 4 — Domain mantığı (saf fonksiyonlar, TDD) ☑
1. ☑ `domain/working_days.py` — iş günü sayımı
2. ☑ `domain/entitlement.py` — kıdeme göre kümülatif hak ediş (29 Şubat dahil)
3. ☑ `domain/balance.py` — earned/used/pending/remaining/available
4. ☑ `domain/workflow.py` — iki adımlı onay ve iptal kuralları (Aşama 5'te API'ye bağlanır)
5. ☑ `domain/requests.py` — SPEC §5.5 / §6 talep doğrulamaları (plana eklendi: bunlar da saf kurallar)
6. ☑ `domain/errors.py` (403/409/422'ye eşlenecek domain hataları), `domain/enums.py` (models'tan taşındı)
- ☑ **Testler önce yazıldı** ve kırmızı görüldü, sonra implementasyon: 110 domain testi.
- ☑ **DoD:** domain testleri yeşil, domain coverage %100, mimari testi (domain → fastapi/sqlalchemy/app.db
  import yasağı) yeşil ve bozuk import ile kırmızıya döndüğü doğrulandı.
- ☑ **Ek doğrulama:** `scripts/mutation_check.py` — 22 bilinçli hata enjekte edildi, 22'si de testlerce yakalandı.

## Aşama 5 — Talep iş akışı API'si ☑
**Sonuç:** 22 uç, 93 API entegrasyon testi (backend toplam 233, coverage %98), mutasyon: domain 23/23 + API 16/16 yakalandı,
compose stack'inde uçtan uca akış ve eşzamanlılık deneyi (kilitli 0/10, kilitsiz 10/10 çift rezervasyon).
SPEC v1.2'ye işlenen yeni kararlar: `scope=actionable`, `actions` alanı, 366 gün sınırı, yönetici atama kuralları.

0. ☑ Seed'e örnek talepler (bugüne göre göreli tarihler; her durumdan; haftanın her gününde geçerli olduğu test edildi)
1. ☑ İzin: preview, create (SPEC §5.5 doğrulamaları), list (scope), detail, approve/reject/cancel
2. ☑ İki adımlı durum makinesi (`domain/workflow.py`, saf fonksiyon): PENDING_MANAGER → PENDING_HR → APPROVED,
   yöneticisiz kullanıcı için PENDING_HR başlangıcı, kendi talebine karar yasağı, iptal kuralları
   (onaylı izin `bugün < start_date`); karar uçlarında `SELECT … FOR UPDATE`
3. ☑ Avans: create (limit, tek pending), list, approve/reject/cancel
4. ☑ `/me/balance`, `/team`, `/dashboard/summary`
5. ☑ İK: `/users` CRUD (döngü kontrolü), `/holidays`, `/balance-adjustments`
- **Testler:** rol × endpoint yetki matrisi, tüm 409/422 senaryoları, onay sonrası bakiye düşümü,
  red gerekçesi zorunluluğu, başka ekibin talebine 403.
- ☑ **DoD:** pytest yeşil; coverage domain %100, servis %94–99 (hedef ≥ %85).
- **Commitler:** (sapma) API tek commit: `main.py` tüm router'ları kaydettiği için gruplara bölmek ara
  commit'lerde kırık test demekti; CLAUDE.md "kırık testle commit atma" kuralı öncelikli tutuldu.

## Aşama 6 — Arayüz ☑
**Sonuç:** 4 sayfa (Pano, Taleplerim, Yönetici Paneli, İK İşlemleri), frontend 45 test (11 dosya), lint 0 uyarı,
build yeşil; üç rol tarayıcıda (Playwright, compose stack'i) uçtan uca denendi.
1. ☑ Pano (bakiye kartı + son talepler), izin formu (iş günü ön izlemesi **sunucudan**: tatil listesi
   istemcide tekrarlanmaz), avans formu, taleplerim (izin/avans sekmeleri)
2. ☑ Yönetici paneli: kararımı bekleyenler, özet kartlar, bugün/bu hafta izindekiler, ekip bakiye tablosu
3. ☑ İK: tüm talepler (filtreli), kullanıcı yönetimi, tatiller, bakiye düzeltme + geçmişi
4. ☑ Hatalar: (sapma) istemcide `code` → mesaj tablosu yerine API'nin Türkçe `message`'ı gösterilir; mesajlar
   tek yerde (backend) kalır. Onay/iptal butonları API'nin `actions` alanından gelir, kural istemcide tekrarlanmaz.
   (sapma) Red için modal yerine satır içi gerekçe alanı; gerekçe boşken "Reddet" pasif.
- ☑ **Testler:** form ön izleme/gönderim/hata, red gerekçesi zorunluluğu, `actions`'a göre buton görünürlüğü,
  iptal onayı, yönetici paneli, kullanıcı yönetimi (yönetici seçenekleri, döngü hatası, oluşturma), biçimlendirme.
  Testler ilk çalıştırmada geçtiği için 2 bilinçli hata enjekte edildi (gerekçe trim'i, iptal butonu koşulu): ikisi de yakalandı.
- ☑ **DoD / tarayıcı denemesi:** çalışan izin oluşturur (5 iş günü) → yönetici onaylar → İK onaylar → çalışanın
  kullanılabilir bakiyesi 39 → 34; çalışan `/ik`'ye URL ile giremez; konsol hatası yok; İK sekmelerinin hepsi açıldı.
- **Tarayıcıda bulunan hata:** `/ik`'de çıkış yapılınca "dönüş adresi" `/ik` olarak saklanıyor, sonraki kullanıcı
  girişte oraya gidip "Erişim engellendi" görüyordu (React Router geçişi `startTransition` içinde, `logout` değil →
  arada "kullanıcı yok, eski sayfa" render'ı). Önce kırmızı test (`App.logout.test.tsx`), sonra düzeltme.

## Aşama 7 — E2E testler ☑
**Sonuç:** 9 E2E testi (3 senaryo dosyası), temiz stack (`down -v` → `up --build`) üzerinde ve art arda ikinci
çalıştırmada yeşil (~13 sn).
1. ☑ `e2e/` pytest-playwright projesi (uv), compose stack'ine (nginx :3000, `/api` aynı origin) karşı çalışır.
   Her test kendi yönetici + çalışanını İK API'siyle oluşturur (benzersiz e-posta, rastgele parola), sonra
   pasifleştirir → demo verisinden ve önceki çalışmalardan bağımsız, tekrar çalıştırılabilir.
2. ☑ SPEC §10 senaryoları:
   - (1) çalışan formdan yıllık izin ister → bekleyen gün anında rezerve (kullanılabilir düşer, kullanılan
     değişmez) → yönetici ön onay (kuyruğundan çıkar) → İK son onay → kullanılan/kalan/kullanılabilir tam olarak
     iş günü kadar değişir. Beklenen değerler API'den okunur, iş günü ön izlemeyle çapraz kontrol edilir.
   - (2) avans → yönetici gerekçesiz reddedemez → gerekçeyle reddeder → çalışan "Reddedildi" ve gerekçeyi görür.
   - (3) anonim → login'e; çalışan `/yonetim` ve `/ik`'ye, yönetici `/ik`'ye URL ile giremez; **ayrıca** çalışan
     token'ıyla aynı API çağrıları doğrudan yapılınca 403 (menü gizlemek güvenlik değildir).
- ☑ **E2E'nin bulduğu hata:** "2.500,50" (Türkçe yazım) avans formunda `2.500.50` olarak gönderiliyor, API
  genel bir doğrulama hatası dönüyordu. Önce birim testine Türkçe biçimler eklendi (3 kırmızı), sonra düzeltildi.
- ☑ **Testlerin dişi var mı:** backend'de `require_roles` geçici olarak etkisizleştirildi → 4 API-403 testinden
  3'ü kırmızı (4.'sü `scope=all`, kontrolü servis katmanında olduğu için doğru şekilde yeşil kaldı); UI testleri
  yeşil kaldı, yani sunucu tarafı kontrolü yalnızca API seviyesindeki testler yakalıyor. Kod geri alındı, imaj yeniden kuruldu.
- ☑ **DoD:** komut README ve CLAUDE.md'de; hata durumunda iz + ekran görüntüsü `e2e/test-results/`.

## Aşama 8 — Doğrulama ve sertleştirme ☑
**Sonuç:** backend 256 test, frontend 57, E2E 9, mutasyon 47/47 (domain 26 + API 21), hepsi temiz bir
`git clone` üzerinden README komutlarıyla yeşil.
1. ☑ **Temiz kurulum:** depo boş bir klasöre klonlandı (`.env` yok, izlenmeyen dosya yok) → `docker compose up --build`
   → migration + seed + giriş çalıştı → README'deki test komutları sırayla kopyala-yapıştır çalıştırıldı.
   (Not: imajlar Docker katman önbelleğiyle kuruldu; önbellek dosya içeriğine bağlı olduğundan aynı sonucu verir.)
2. ☑ **`/code-review` (high, `backend/app` + `frontend/src`):** 10 bulgu, her biri kodda doğrulandı; 10'u da gerçekti.
   Her düzeltme önce kırmızı testle yapıldı:
   - Son aktif İK kendini pasifleştirip/düşürüp sistemi kilitleyebiliyordu → `409 last_active_hr`.
   - Pasifken yöneticisi pasifleşen/düşürülen kullanıcı yeniden aktifleşince talepleri onaylayamayacak birine
     gidiyordu → yeniden aktifleştirmede yönetici doğrulanır.
   - Bakiye düzeltmesi kullanıcı kilidini almıyordu (eşzamanlı son onayla bakiye negatife düşebilirdi).
   - "Bu ay onaylanan izin günü" ay sınırını aşan izinleri yanlış sayıyordu → saf domain fonksiyonu.
   - `/holidays?year=0` 500 veriyordu → 422.
   - Açılışta sunucu hatası (502) geçerli oturum token'ını siliyordu → yalnızca 401 siler.
   - Zaman damgaları UTC gününe göre gösteriliyordu (**kendi format testim hatalı davranışı doğru sanıp
     assert ediyordu**) → İstanbul günü.
   - Kullanıcı tablosu atanamayan mevcut yöneticiyi "Yok" gösteriyordu; red notunda 1000 karakter sınırı yoktu.
   - `config.py`'de JWT secret ve demo parolası varsayılan değer olarak kodda duruyordu (CLAUDE.md kuralı ihlali)
     → kaldırıldı, secret yoksa/kısaysa uygulama açılmıyor. Kısmi katılım: Compose'daki geliştirme varsayılanı
     tek adımda `docker compose up` şartı için bilinçli olarak kaldı (değerler zaten `.env.example`'da açık).
     Bu sırada Alembic'in testlerde uygulama logger'larını susturduğu da bulunup düzeltildi.
3. ☑ **SPEC ↔ test:** [docs/IZLENEBILIRLIK.md](IZLENEBILIRLIK.md): 44 kural satırı; tablodaki her test adı
   üretim sırasında test dosyalarında aranıp doğrulandı. Testi olmayan 2 kural bulundu ve testleri eklendi
   (§5.2 tatil değişikliği, §2 alt kademe); kod incelemesinden bağımsız 2 SPEC açığı arayüzde kapatıldı
   (§7 Taleplerim durum filtresi, ekip tablosunda "Kalan"). Otomatik testi olmayanlar belgede açıkça yazılı.
4. ☑ README: kurulum, demo hesapları, iş kuralları özeti, mimari, test komutları, kapsam dışı.
- **SPEC v1.3:** inceleme bulgularından çıkan 3 yeni [V] kural kaydedildi.
- ☑ **DoD:** tüm test paketleri yeşil, README komutları temiz klonda kopyala-yapıştır çalıştı.

## Aşama 9 — Teslim ☑
1. ☑ **Commit geçmişindeki kişisel e-posta temizlendi** (Aşama 8 sonrası son gözden geçirmede bulundu; kullanıcı onayıyla):
   tam yedek (`git bundle`) → `git filter-repo --mailmap` ile GitHub noreply adresi → dosya içeriği (tree hash) ve
   commit mesajlarının yedekle aynı olduğu doğrulandı → `--force-with-lease` → GitHub API'den kontrol. Repo `user.email`
   artık noreply. Eski→yeni hash eşlemesi AGENT_LOGS.md ekinde.
2. ☑ Oturum kaydı → [docs/AGENT_LOGS.md](AGENT_LOGS.md): ham JSONL'den script ile; kullanıcı promptları ve soru
   yanıtları birebir, ajan tarafı özet; kişisel e-posta / demo parolası / JWT / kullanıcı dizini maskelenir ve çıktı
   bu değerler için ayrıca taranır (bulgu: 0).
3. ☑ Son kontrol: repo linki, CLAUDE.md, SPEC.md, PLAN.md, IZLENEBILIRLIK.md, AGENT_LOGS.md.

## Riskler
| Risk | Önlem |
|---|---|
| Docker makinede kurulu değil | Aşama 2'den önce Docker Desktop kurulmalı |
| Dini bayram tarihleri yanlış seed edilebilir | Seed kaynağı belirtilir; İK ekrandan düzeltebilir |
| Windows CRLF → container'da script hatası | `.gitattributes` `eol=lf` |
| Testlerin sahte güven vermesi | CLAUDE.md kuralı: davranış assert'i; Aşama 8'de test incelemesi |
