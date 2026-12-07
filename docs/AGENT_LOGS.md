# Ajan Oturum Kayıtları — İzin & Talep Takip Uygulaması

Bu dosya, uygulamanın geliştirildiği **tek Claude Code oturumunun** (Claude Opus 5.5, VS Code eklentisi) okunabilir dökümüdür.

- **Kullanıcı promptları birebir** korunmuştur (ham kayıttan script ile alındı; yalnızca editörün otomatik eklediği
  `<ide_opened_file>` / `<system-reminder>` etiketleri çıkarıldı). Ajanın sorduğu soruların yanıtları da birebirdir.
- **Ajan tarafı özettir:** her istekte ne yapıldığı, nasıl doğrulandığı ve hangi hataların yakalandığı.
- **Maskeleme:** kişisel e-posta, demo parolası, JWT secret/token ve kullanıcı dizini adı `<…>` ile değiştirildi;
  üretilen dosya maskelemeden sonra bu değerler için ayrıca tarandı.
- Oturum uzunluğu nedeniyle ajanın bağlamı bir kez otomatik özetlendi (#8 sırasında); istek dizisi eksiksizdir.

## Genel bakış

| | |
|---|---|
| Tarih | 07.12.2026 15:21 – 07.12.2026 22:30 (İstanbul) |
| Kullanıcı istekleri | 12 |
| Ajan araç çağrıları | 467 (ana oturum) + 14 (kod inceleme alt ajanı) |
| Commit | 33 ([GitHub](https://github.com/Gokdenizzzngn/izin-takip-uygulamasi/commits/main)) |
| Son durum | backend 256 test, frontend 58, E2E 9, mutasyon 47/47 — hepsi yeşil |

### Değerlendirme için öne çıkanlar
- **Planlama:** SPEC ve PLAN koddan önce yazıldı (#3); her kural [K]/[V] etiketli; görev metniyle çelişen kullanıcı
  isteği bildirilip birlikte karar verildi (#4); plandan her sapma gerekçesiyle PLAN.md'ye yazıldı.
- **Doğrulama:** TDD (kırmızı görülmeden kod yok), mutasyon testi (#6, #7, #10), gerçek tarayıcı (#8), E2E (#9),
  eşzamanlılık deneyi (#7), temiz klondan kurulum (#10), SPEC ↔ test izlenebilirliği (#10).
- **Hata yakalama:** geçersiz deney sonucunun sebebi (öksüz süreçler, #7), testlerin göremediği CRLF bozulması (#6),
  tarayıcıda bulunan çıkış hatası (#8), E2E'nin bulduğu tutar hatası (#9), kod incelemesinin 10 bulgusu ve hatalı
  davranışı onaylayan kendi testi (#10), commit'lerdeki kişisel e-posta (#11), raporda uydurulmuş commit hash'i (#11).

## #1 — 07.12.2026 15:21

**Kullanıcı:**

_(Ek: görev metni dosyası `İzinTakip.txt`; içeriği [docs/GOREV.txt](GOREV.txt) ile aynıdır.)_

```text
Verdiğim .txt dosyasını incele, analiz et ve aşama şeklinde ne yapacağımızı bi özet çıkar.
```

**Ajan (özet):**

**Aşama: analiz.** Görev dosyası okundu; değerlendirme ölçütleri (planlama, doğrulama, hata yakalama) ve zorunlu
kapsam çıkarıldı; 0–9 arası aşamalı bir yol haritası önerildi (her aşamada "bitti" tanımı ve doğrulama adımıyla).
Teknoloji önerisi TypeScript yığınıydı; Python/FastAPI alternatif olarak belirtildi. Kod yazılmadı.

<sub>Araç çağrıları: yok</sub>

## #2 — 07.12.2026 15:26

**Kullanıcı:**

```text
Python kullan. (FastAPI, React). Aşama 0 ile başla.
```

**Ajanın sorularına kullanıcı yanıtları:**

- _GitHub reposu (hesabın: Gokdenizzzngn) nasıl oluşturulsun? Değerlendiriciler commit geçmişini görebilmeli._ → **Public (Önerilen)**
- _Yıllık izin hakkı nasıl hesaplansın?_ → **Kıdeme göre (Önerilen)**
- _İzin günü sayılırken neler düşülsün?_ → **Hafta sonu + resmi tatil (Önerilen)**
- _Uygulamada hangi izin türleri olsun?_ → **Yıllık + Mazeret + Ücretsiz (Önerilen)**

**Ajan (özet):**

**Aşama 0: hazırlık.** Kullanıcının seçimiyle yığın Python/FastAPI + React oldu. Belirsiz iş kuralları için
4 soru soruldu (yanıtlar yukarıda birebir). `CLAUDE.md` (yığın, komutlar, zorunlu çalışma kuralları: önce plan,
çalıştırmadan "bitti" yok, davranışı doğrulayan test, küçük commit, Docker'ı erken doğrula), `.gitignore`,
`.gitattributes` (LF), `.editorconfig`, iskelet README yazıldı; public GitHub reposu açıldı (`c3afa05`).
**Yakalanan:** Docker'ın makinede kurulu olmadığı tespit edilip kullanıcıya erkenden bildirildi.

<sub>Araç çağrıları: Write 7, PowerShell 6, AskUserQuestion 1</sub>

## #3 — 07.12.2026 15:47

**Kullanıcı:**

```text
Başla
```

**Ajan (özet):**

**Aşama 1: SPEC ve PLAN.** `docs/SPEC.md` (roller/yetki matrisi, veri modeli, durum akışı, izin/avans kuralları,
API, test stratejisi; her kural [K] kullanıcı kararı / [V] ajan varsayımı olarak etiketli) ve `docs/PLAN.md`
(aşamalar, her aşamanın DoD'u, riskler) yazıldı (`da155b7`).
**Ajanın kendi düzeltmesi:** İlk taslaktaki "son onayda diğer bekleyen talepleri de say" kuralı, geçerli bir talebin
başka bir bekleyen talep yüzünden onaylanamamasına yol açıyordu; "onay sonrası kalan negatife düşmesin" olarak
düzeltildi. Varsayımlar kullanıcının onayına sunuldu.

<sub>Araç çağrıları: Write 2, Edit 1, PowerShell 1</sub>

## #4 — 07.12.2026 15:54

**Kullanıcı:**

```text
1.madde için yönetici yerine sadece İK izinleri onaylasın (7.Madde için de yönetici yerine direk İK onayı olsun). 4. Madde için izin gününden bir önceki güne kadar iptal etme şansı olsun. Diğerleri aynı kalabilir. Aşama 2'ye geçebilirsin.
```

**Ajanın sorularına kullanıcı yanıtları:**

- _Görev metni 'yönetici tarafından onaylama/reddetme' istiyor, sen ise onayın İK'da olmasını istedin. Onay akışı nasıl olsun?_ → **İki adım: Yönetici → İK (Önerilen)**
- _Onaylanmış talebin iptali (izin başlangıcından bir gün öncesine kadar) avans talepleri için de geçerli olsun mu?_ → **Hayır, sadece izin (Önerilen)**

**Ajan (özet):**

**SPEC v1.1 + Aşama 2: altyapı.** Kullanıcının "yalnızca İK onaylasın" isteği görev metniyle ("yönetici tarafından
onaylama") çelişiyordu; ajan çelişkiyi bildirip seçenek sundu, kullanıcı iki adımlı Yönetici → İK akışını seçti
(`90e3b69`). Ardından FastAPI + SQLAlchemy modelleri, Alembic migration, idempotent seed, React/Vite iskeleti ve
tek adımlı compose stack'i (db → migrate+seed → nginx) kuruldu (`fe1c42f`…`7837788`). Docker Desktop kullanıcı
dizininde bulunup başlatıldı.
**Doğrulama:** pytest (gerçek PostgreSQL test DB'si, şema migration'larla), vitest, lint, build, `down -v → up --build`,
nginx üzerinden `/api/health`, SPA alt URL yenilemesi, seed'in tekrar çalışınca kayıt çoğaltmaması.
**Yakalananlar:** (1) Migration okunurken enum kolonlarında CHECK constraint olmadığı görüldü (`native_enum=False`
için `create_constraint=True` şart); düzeltilip DB'nin geçersiz rolü reddettiği denendi. (2) `uv init` kullanıcının
e-posta adresini `pyproject.toml`'a yazmıştı; public repo olduğu için kaldırıldı. (3) Ruff komut sırası hatalıydı.
(4) CLAUDE.md'deki sürümler gerçeğe uymuyordu. **Sapma:** örnek talepler Aşama 5'e ertelendi (gerekçesiyle PLAN'a yazıldı).

<sub>Araç çağrıları: Write 27, Edit 25, Bash 16, PowerShell 12, AskUserQuestion 1, Grep 1, ToolSearch 1, WebSearch 1, Read 1</sub>

## #5 — 07.12.2026 16:06

**Kullanıcı:**

```text
Aşama 3'e geçebilirsin.
```

**Ajan (özet):**

**Aşama 3: kimlik doğrulama ve yetki.** JWT girişi, `/auth/me`, `get_current_user` / `require_roles`, tek tip hata
gövdesi; frontend'de login, rol menüsü, korumalı route'lar, 401'de otomatik çıkış (`da7ecf0`…`a11f850`).
Bilinmeyen e-posta ve yanlış parola aynı 401'i alıyor; oturum açıkken pasifleştirilen kullanıcı hemen erişimini kaybediyor.
**Doğrulama:** backend 20, frontend 17 test; compose stack'inde üç rolle nginx üzerinden giriş.
**Yakalananlar:** (1) JWT secret 29 bayttı (HS256 için < 32), test uyarısıyla görüldü ve uzatıldı. (2) Vitest geçerken
`tsc` bir tip hatası buldu → CLAUDE.md'ye "frontend doğrulaması = test + lint + build" kuralı eklendi.
(3) Testte ölü kod, gerçek bir yönlendirme testine çevrildi. Arayüzün henüz gerçek tarayıcıda denenmediği açıkça belirtildi.

<sub>Araç çağrıları: Write 25, Bash 9, Edit 4, PowerShell 2, Read 1</sub>

## #6 — 07.12.2026 16:22

**Kullanıcı:**

```text
Aşama 4'e geçebilirsin.
```

**Ajan (özet):**

**Aşama 4: domain mantığı (TDD).** İş günü sayımı, kıdeme göre hak ediş, bakiye, iki adımlı onay akışı ve talep
doğrulamaları DB'den bağımsız saf fonksiyonlar olarak yazıldı; testler önce yazılıp kırmızı görüldü (`a54e684`…`b042d40`).
**Doğrulama:** 110 domain testi, domain coverage %100; testlerdeki takvim varsayımları (ör. 7 Aralık 2026 = Pazartesi)
ayrıca hesaplanarak kontrol edildi; domain'in altyapı import etmediğini denetleyen mimari testi, kasıtlı bir import ile
kırmızıya döndürülerek sınandı; **mutasyon kontrolü** script'i yazıldı: 22 bilinçli hata, 22'si yakalandı.
**Yakalananlar:** Mutasyon script'i dosyaları geri yazarken Windows'ta satır sonlarını CRLF'e çeviriyordu (testler geçtiği
için görünmüyordu); bayt düzeyinde geri yazacak şekilde düzeltildi. SPEC'teki 403/409 belirsizliği netleştirildi.

<sub>Araç çağrıları: Write 16, Bash 11, Edit 5, Read 1, PowerShell 1</sub>

## #7 — 07.12.2026 16:34

**Kullanıcı:**

```text
Aşama 5'e geçebilirsin.
```

**Ajan (özet):**

**Aşama 5: talep iş akışı API'si.** 22 uç (izin/avans oluştur-listele-onay-ret-iptal, bakiye, ekip, panel özeti,
İK yönetimi), talep yanıtlarında izleyiciye göre `actions` bayrakları, bugüne göre göreli tarihli örnek seed talepleri
(`674a763`…`1b703eb`).
**Doğrulama:** 233 backend testi (93 API), coverage %98; mutasyon domain 23/23, servis/API 16/16; gerçek stack'te iki
adımlı onay sonrası bakiye düşüşü; **eşzamanlılık deneyi:** satır kilidi kapalıyken 10/10 turda bakiye aşıldı, açıkken 0/10.
**Yakalananlar:** (1) İlk yarış deneyi "kilitsiz de sorun yok" dedi; sonuca güvenilmeyip araştırıldı: Windows'ta öksüz
kalmış 12 uvicorn worker'ı portu dinleyip eski kodla cevap veriyordu; temizlenip deney doğru kurguyla tekrarlandı ve
tuzak CLAUDE.md'ye yazıldı. (2) Mutasyon testi 2 test açığı buldu (İK'nın kendi talebinin onay listesine düşmesi;
mazeret/ücretsiz iznin bakiyeden düşülmesi) → testler eklendi. (3) İmport edilmemiş fonksiyon kullanan bir mutantın
sahte "yakalandı" sonucu vereceği fark edilip düzeltildi. (4) Sınırsız tarih aralığı DoS riski → 366 gün sınırı (TDD).
(5) Yöneticisi kaldırılan çalışanın bekleyen talepleri takılı kalıyordu → İK'ya taşınıyor. (6) Ölü sabit, SQL'de Python
`True`, 0 günlük düzeltmede yanlış 409. **Sapma:** API tek commit (ara commit'ler kırık test demekti; kural öncelikli tutuldu).

<sub>Araç çağrıları: Bash 34, Write 21, Edit 21, Read 6, PowerShell 5, Grep 1</sub>

## #8 — 07.12.2026 17:13

**Kullanıcı:**

```text
Aşama 6'ya geçebilirsin.
```

**Ajan (özet):**

**Aşama 6: arayüz.** Pano, Taleplerim (izin/avans formları, sunucudan iş günü ön izlemesi), Yönetici Paneli, İK
İşlemleri (tüm talepler, kullanıcılar, bakiye düzeltme, tatiller) (`6ae56c9`…`d52c32f`). Butonlar API'nin `actions`
alanından geliyor; hata mesajları API'den Türkçe.
**Doğrulama:** 45 vitest testi + lint + build. Testler ilk seferde geçtiği için 2 bilinçli hata enjekte edildi, ikisi de
yakalandı. **Gerçek tarayıcıda** (Playwright, compose stack'i) üç rolle uçtan uca akış: izin → yönetici → İK, bakiye
39 → 34; ekran görüntüleri tek tek incelendi (bir görüntünün "Yükleniyor…" anında alındığı fark edilip tekrar alındı).
**Yakalanan:** Tarayıcı denemesinde `/ik`'de çıkış yapınca sonraki kullanıcının o sayfaya yönlendirildiği bulundu
(React Router geçişi `startTransition` içinde, çıkış değil). Önce hatayı yeniden üreten test yazılıp kırmızı görüldü,
sonra düzeltildi (`33c111e`).

<sub>Araç çağrıları: Bash 34, Write 25, Read 7, Edit 1</sub>

## #9 — 07.12.2026 17:26

**Kullanıcı:**

```text
Aşama 7'ye geçebilirsin.
```

**Ajan (özet):**

**Aşama 7: E2E testleri.** `e2e/` pytest-playwright projesi: her test kendi yönetici + çalışanını İK API'siyle
oluşturuyor (demo verisinden bağımsız, tekrar çalıştırılabilir). SPEC §10'daki üç senaryo: iki adımlı onay ve tam bakiye
değişimi, gerekçeli avans reddi, yetkisiz sayfa + doğrudan API çağrısına 403 (`41bf705`…`6fe7afe`).
**Doğrulama:** 9 test temiz stack'te ve art arda ikinci çalıştırmada yeşil. Testlerin dişi olduğunu görmek için backend'de
rol kontrolü geçici olarak kapatıldı: API-403 testleri kırmızıya döndü, yalnızca arayüz testleri yeşil kalırdı.
**Yakalanan:** E2E, "2.500,50" gibi Türkçe yazılmış avans tutarının API'ye `2.500.50` olarak gittiğini buldu; önce birim
testine Türkçe biçimler eklendi (3 kırmızı), sonra düzeltildi.

<sub>Araç çağrıları: Bash 29</sub>

## #10 — 07.12.2026 21:49

**Kullanıcı:**

```text
Aşama 8'e geçebilirsin.
```

**Ajan (özet):**

**Aşama 8: doğrulama ve sertleştirme.** (1) `/code-review` (high) bir alt ajanla çalıştırıldı: 10 bulgu; her biri kodda
doğrulandı, 10'u da gerçekti ve her düzeltme önce kırmızı testle yapıldı: son aktif İK kendini pasifleştirip sistemi
kilitleyebiliyordu; yeniden aktifleşen kullanıcının yöneticisi geçersiz olabiliyordu; bakiye düzeltmesi kilit almıyordu;
aylık panel sayısı ay sınırını aşan izinleri yanlış sayıyordu; `year=0` 500 veriyordu; 502'de oturum token'ı siliniyordu;
zaman damgaları UTC gününe göre gösteriliyordu (**ajanın kendi format testi hatalı davranışı doğru diye assert ediyordu**);
JWT secret ve demo parolası kodda varsayılan değerdi (CLAUDE.md ihlali; Compose'daki geliştirme varsayılanı tek adımlı
çalıştırma şartı için gerekçeyle bırakıldı). Bu sırada Alembic'in testlerde uygulama logger'larını susturduğu da bulundu.
Yeni kurallar SPEC v1.3'e yazıldı, 8 yeni mutant eklendi (bir mutant hayatta kaldı → eksik test eklendi; sonuç 47/47).
(2) SPEC ↔ test izlenebilirlik tablosu: 44 kural; tablodaki her test adı script ile dosyalarda aranıp doğrulandı; testi
olmayan 2 kural ve arayüzde eksik 2 SPEC maddesi bulunup kapatıldı; otomatik testi olmayan kısım (eşzamanlılık kilidi)
belgede açıkça yazıldı. (3) README yeniden yazıldı (Node sürümü gibi iddialar repo ile karşılaştırıldı). (4) Depo boş
klasöre klonlanıp (.env yok) README komutları sırayla çalıştırıldı: backend 256, frontend 57, E2E 9, mutasyon 47/47
(`62b7aee`…`eab2fc3`). Aşama sırasında Docker Desktop kapanmıştı; testlerin bağlantı hatasının sebebi bulunup
Docker yeniden başlatıldı.

<sub>Araç çağrıları: Bash 67, Skill 1, PowerShell 1, Edit 1</sub>

## #11 — 07.12.2026 22:22

**Kullanıcı:**

```text
Bana şu ana kadar yaptıklarının bir özet raporunu ver. Uygulama nasıl çalışıyor, ne yaptık anlat. Gizli bilgileri ve eksiklerin varsa tüm uygulamayı gözden geçir . Eksik yoksa Aşama 9'a geç.
```

**Ajan (özet):**

**Özet rapor ve son gözden geçirme.** Kullanıcıya uygulamanın işleyişi ve yapılanlar raporlandı.
**Gizli bilgi taraması:** takip edilen dosyalar ve tüm git geçmişi parola, anahtar, JWT, kişisel e-posta/isim ve kullanıcı
dizini yolu için tarandı: içerikte bulgu yok. Ancak **31 commit'in yazar bilgisinde kullanıcının kişisel e-postası**
vardı (git ayarından geliyor; dosya içeriği değil). Geçmişi yeniden yazmak ve zorla push etmek geri alınması zor bir işlem
olduğu için karar kullanıcıya bırakıldı.
**Eksik taraması:** İK'nın işe giriş tarihini (kıdemi, dolayısıyla bakiyeyi belirler) arayüzden düzeltemediği bulundu;
API destekliyordu. Önce test (düzeltme olmadan kırmızı olduğu ayrıca doğrulandı), sonra düzeltme; E2E tekrar yeşil
(`c48156e`). Plandaki eskimiş bir durum işareti düzeltildi.
**Ajan hatası (sonradan düzeltildi):** Raporda bu düzeltmenin commit'i "`6f…`" olarak yazılmıştı; bu gerçek bir hash
değildi, kontrol edilmeden yazılmıştı. Doğrusu `907c6de`, geçmiş yeniden yazıldıktan sonra `c48156e` (bkz. #12).

<sub>Araç çağrıları: Bash 13</sub>

## #12 — 07.12.2026 22:30

**Kullanıcı:**

```text
Geçmişi temizle. Sonra Aşama 9'a geç.
```

**Ajan (özet):**

**Geçmişin temizlenmesi + Aşama 9: teslim.** Kullanıcının GitHub noreply adresi `gh api user` ile alındı; repo
tam yedeği (`git bundle`) alınıp doğrulandı; `git filter-repo --mailmap` ile 33 commit'in yazar/committer e-postası
değiştirildi. Push'tan önce dosya içeriğinin (tree hash) ve tüm commit mesajlarının yedekle birebir aynı olduğu
doğrulandı; `--force-with-lease` ile push edildi; GitHub API'den 33 commit'in yeni adresle döndüğü kontrol edildi.
Repo için `user.email` noreply adresine ayarlandı. Bu kayıt dosyası (`docs/AGENT_LOGS.md`) ham oturum kaydından bir
script ile üretildi: kullanıcı promptları ve soru yanıtları birebir, ajan tarafı özet; maskeleme sonrası çıktı ayrıca tarandı.
**Açıkça belirtilen sınır:** yeniden yazım, push'tan önce alınmış kopyalardaki ve GitHub'ın eski commit'leri hash ile
önbellekte tutmasındaki adresi silemez; kullanıcının global git ayarı da kişisel adreste kaldı (yalnızca bu repo değiştirildi).

<sub>Araç çağrıları: Bash 20, Read 2</sub>

## Ek: commit hash eşlemesi

#12'de commit yazar e-postası değiştirilmek üzere geçmiş yeniden yazıldı; dosya içerikleri ve mesajlar aynıdır,
yalnızca hash'ler değişti. Oturum içindeki raporlarda geçen eski hash'lerin yeni karşılıkları:

| Yeni | Eski | Commit |
|---|---|---|
| `c3afa05` | `da7f5ca` | chore: initialize repository with agent guidelines |
| `da155b7` | `e5a5e42` | docs: add functional spec and implementation plan |
| `90e3b69` | `4b0688d` | docs(spec): two-step manager->HR approval and approved-leave cancellation |
| `fe1c42f` | `26bdc18` | feat(backend): FastAPI skeleton, data model, migration and seed |
| `3445cd8` | `1331812` | feat(frontend): React + Vite + TS skeleton with API client |
| `2d9fc9f` | `23ce20f` | build: one-step docker compose stack |
| `7837788` | `4864893` | docs: sync CLAUDE.md, README and PLAN with phase 2 results |
| `da7ecf0` | `b4e651c` | feat(auth): JWT login, current-user and role guard dependencies |
| `5d331d0` | `5bbb78f` | feat(frontend): login, session handling and role-based routing |
| `a11f850` | `df0fb54` | docs: mark phase 3 done; note build-time type checking and auth decisions |
| `a54e684` | `6986b31` | refactor: move enums into the pure domain package |
| `72408f5` | `040fed8` | feat(domain): leave, balance, approval workflow and request rules (TDD) |
| `30c4eef` | `f137e60` | test: add domain mutation check script; enforce LF in ruff format |
| `b042d40` | `a13f158` | docs: mark phase 4 done; clarify 403 vs 409 decision semantics |
| `674a763` | `5d83684` | feat(domain): cap a leave request at 366 calendar days |
| `86bd91f` | `462e76f` | feat(api): leave/advance workflow, balances, team dashboard, HR admin |
| `05e6750` | `9125e8c` | feat(seed): sample requests in every state, dates relative to today |
| `8378fe5` | `610ba0f` | test: extend mutation check to the service/API layer |
| `1b703eb` | `56da809` | docs: SPEC v1.2 decisions from phase 5, plan status, env pitfalls |
| `6ae56c9` | `22f0408` | feat(ui): dashboard, my requests, manager panel and HR pages |
| `33c111e` | `bb47d94` | fix(ui): logout must not keep the previous user's page as return path |
| `d52c32f` | `7e31e56` | docs: phase 6 results and deviations |
| `41bf705` | `6735dbb` | fix(ui): accept Turkish-formatted advance amounts like 2.500,50 |
| `4e3454b` | `002c90e` | test(e2e): Playwright scenarios for leave, advance and access control |
| `6fe7afe` | `dbafbf6` | docs: phase 7 results, E2E commands and pitfalls |
| `62b7aee` | `f40af3c` | fix(api): rules found in code review (HR lockout, stale manager, month stats) |
| `700a1e2` | `eeab5b5` | fix(config): no secret defaults in code; fail fast on missing JWT secret |
| `75ab516` | `213bd1e` | fix(ui): review findings and SPEC §7 gaps |
| `a113a45` | `4a18918` | test: cover two SPEC rules that had no test |
| `13e1353` | `87ccd29` | docs: full README and SPEC-to-test traceability table |
| `eab2fc3` | `c1f2c14` | docs: phase 8 results |
| `c48156e` | `907c6de` | fix(ui): HR can correct a user's hire date (SPEC §7) |
| `3f97b3d` | `5b224ba` | docs: close stale plan item, trace hire-date editing |
