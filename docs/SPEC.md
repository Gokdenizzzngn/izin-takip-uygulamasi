# SPEC — İzin & Talep Takip Uygulaması

> İş kuralları için tek doğru kaynak bu dosyadır. Kod bu dosyayla çelişirse kod düzeltilir.
> **[K]** = Kullanıcı kararı · **[V]** = Ajan varsayımı (kullanıcı onayına açık, değişebilir)

## 1. Amaç ve kapsam
Bir şirkette çalışanların izin ve avans taleplerini oluşturduğu, yöneticilerin onaylayıp reddettiği,
İK'nın tüm süreci izlediği bir web uygulaması.

**Kapsam içi:** Rol bazlı giriş, izin talebi, avans talebi, onay/red akışı, kalan izin hesabı,
yönetici paneli, İK yönetim ekranları (kullanıcı, tatil, bakiye düzeltmesi), birim + E2E testler,
`docker compose up` ile tek adımda çalışma.

**Kapsam dışı [V]:** Yarım gün / saatlik izin, e-posta bildirimi, bordro entegrasyonu, avans geri ödeme takibi, dosya eki, çoklu şirket, yaşa bağlı ek izin hakkı,
arife günlerinin yarım gün sayılması.

## 2. Roller ve yetkiler

| Yetki | Çalışan | Yönetici | İK |
|---|:-:|:-:|:-:|
| Kendi izin/avans talebini oluşturma, görme, iptal (§4 kurallarıyla) | ✓ | ✓ | ✓ |
| Kendi kalan izin hakkını görme | ✓ | ✓ | ✓ |
| Doğrudan bağlı çalışanlarının taleplerini görme | – | ✓ | ✓ |
| **1. adım:** Doğrudan bağlı çalışanlarının taleplerine ön onay / red | – | ✓ | – |
| **2. adım:** Yönetici onayından geçmiş taleplere son onay / red | – | – | ✓ |
| Ekip paneli (bekleyen talepler, ekip bakiyeleri, izindekiler) | – | ✓ | ✓ (tüm şirket) |
| Tüm talepleri görme | – | – | ✓ |
| Kullanıcı oluşturma/düzenleme (rol, yönetici, işe giriş tarihi, aktiflik) | – | – | ✓ |
| Resmi tatil yönetimi | – | – | ✓ |
| İzin bakiyesi düzeltmesi (devir/manuel düzeltme kaydı) | – | – | ✓ |

**[K] İki adımlı onay (izin ve avans için ortak):**
1. **Yönetici adımı:** Talep sahibinin `manager_id` alanındaki kullanıcı ön onay verir veya reddeder.
2. **İK adımı:** Herhangi bir İK kullanıcısı son onayı verir veya reddeder. Talep ancak bu adımda `APPROVED` olur.
- Talep sahibinin yöneticisi yoksa yönetici adımı atlanır, talep doğrudan İK adımında başlar [V].
- **Hiç kimse kendi talebine hiçbir adımda karar veremez** (örn. İK çalışanının talebine başka bir İK kullanıcısı
  karar verir) [V].
- Gerekçe: Görev metni yönetici onayını istiyor, kullanıcı ise son kararın İK'da olmasını istedi; iki adımlı
  akış ikisini de karşılar.

- Yönetici de bir çalışandır; kendi talepleri kendi yöneticisine gider.
- Yönetici yalnızca **doğrudan** bağlı çalışanları görür (alt kademeler kapsam dışı) [V].
- Yetkilendirme her endpoint'te sunucu tarafında yapılır. Yetkisi olmayan kaynağa erişim → `403`.

## 3. Veri modeli (özet)

**User**
`id, email (unique), full_name, password_hash, role (EMPLOYEE|MANAGER|HR), manager_id (nullable → User),
hire_date (date), is_active, created_at`
- `manager_id` döngü oluşturamaz; kullanıcı kendi yöneticisi olamaz (`422 manager_cycle`).
- Pasif (`is_active=false`) kullanıcı giriş yapamaz.
- **[V]** Yönetici olarak yalnızca aktif MANAGER veya HR rolündeki kullanıcı atanabilir (`422 invalid_manager`).
- **[V]** Aktif çalışanı olan kullanıcı pasifleştirilemez veya EMPLOYEE rolüne düşürülemez (`409 has_active_reports`).
- **[V]** Kullanıcının yöneticisi kaldırılırsa `PENDING_MANAGER` durumundaki talepleri `PENDING_HR`'a taşınır
  (aksi halde hiçbir onaylayıcıya düşmeyip takılı kalırlardı). Yönetici değiştirilirse bekleyen yönetici
  adımı yeni yöneticiye geçer.
- **[V]** Pasif bir kullanıcı yeniden aktifleştirilirken mevcut yöneticisi tekrar doğrulanır: o arada
  pasifleştirilmiş veya EMPLOYEE'ye düşürülmüşse → `422 invalid_manager` (aynı istekte geçerli yeni yönetici
  verilebilir). Aksi halde talepleri onaylayamayacak birine giderdi.
- **[V]** Sistemde her zaman en az bir aktif İK kalır: son aktif İK pasifleştirilemez veya rolü değiştirilemez
  (`409 last_active_hr`). Aksi halde `PENDING_HR` talepler ve kullanıcı yönetimi kalıcı olarak kilitlenirdi.

**LeaveRequest**
`id, user_id, leave_type (ANNUAL|EXCUSE|UNPAID), start_date, end_date, working_days, reason,
status, <karar alanları>, cancelled_at, created_at, updated_at`

**AdvanceRequest**
`id, user_id, amount NUMERIC(12,2), currency ('TRY'), reason, status, <karar alanları>,
cancelled_at, created_at, updated_at`

**Karar alanları** (her iki talep tablosunda):
`manager_decided_by_id, manager_decided_at, manager_note, hr_decided_by_id, hr_decided_at, hr_note`

**PublicHoliday**
`id, date (unique), name`

**LeaveBalanceAdjustment** (İK manuel düzeltme kaydı)
`id, user_id, days (pozitif/negatif tam sayı), note (zorunlu), created_by_id, created_at`

## 4. Talep durum akışı (izin ve avans için ortak)

```
                  yönetici onayı                 İK onayı
PENDING_MANAGER ───────────────► PENDING_HR ───────────────► APPROVED
      │                              │                           │
      │ yönetici reddi               │ İK reddi                  │ (sadece izin, başlangıçtan önce)
      ▼                              ▼                           ▼
  REJECTED                       REJECTED                    CANCELLED
      
PENDING_MANAGER / PENDING_HR ── talep sahibi iptali ──► CANCELLED
```
- Yöneticisi olan kullanıcının talebi `PENDING_MANAGER`, yöneticisi olmayanınki `PENDING_HR` ile başlar.
- Yönetici yalnızca `PENDING_MANAGER`, İK yalnızca `PENDING_HR` durumundaki talebe karar verebilir.
  Yanlış durumdaki talebe karar → `409 Conflict`.
- Hata ayrımı: talebin hiçbir adımında onaylayıcı olmayan kullanıcı (veya kendi talebi) → `403`;
  onaylayıcı olup talep onun adımında değilse ya da talep sonuçlanmışsa → `409`.
- İK rolündeki bir kullanıcı aynı zamanda talep sahibinin yöneticisiyse her iki adıma da karar verebilir
  (adımlar yine sırayla işler).
- Reddetmede not (gerekçe) zorunludur; onayda isteğe bağlıdır. Karar veren ve zaman ilgili adımın
  alanlarına (`manager_*` / `hr_*`) yazılır.

**İptal kuralları (yalnızca talep sahibi):**
- `PENDING_MANAGER` veya `PENDING_HR` durumundaki her talep iptal edilebilir.
- **[K] Onaylanmış izin talebi**, `bugün < start_date` olduğu sürece (yani izin başlangıcından bir önceki
  güne kadar) iptal edilebilir. İptal edilen yıllık iznin günleri bakiyeye otomatik geri döner
  (`used` yalnızca `APPROVED` talepleri sayar).
- **[K] Onaylanmış avans talebi iptal edilemez.**
- `REJECTED` / `CANCELLED` talep iptal edilemez. Kural ihlali → `409`.

## 5. İzin kuralları

### 5.1 İzin türleri [K]
| Tür | Kod | Bakiyeden düşer mi? | Gerekçe |
|---|---|:-:|---|
| Yıllık izin | `ANNUAL` | **Evet** | İsteğe bağlı |
| Mazeret izni | `EXCUSE` | Hayır | Zorunlu |
| Ücretsiz izin | `UNPAID` | Hayır | Zorunlu |

### 5.2 Gün sayımı [K]
- `working_days` = `[start_date, end_date]` (iki uç dahil) aralığındaki, **Cumartesi/Pazar olmayan ve
  `PublicHoliday` tablosunda bulunmayan** gün sayısı.
- `working_days`, talep oluşturulurken **sunucuda** hesaplanır ve talebe yazılır (istemciden alınmaz).
  Sonradan tatil listesi değişse de mevcut talebin gün sayısı değişmez [V].
- `working_days = 0` olan talep (örn. sadece hafta sonu) reddedilir → `422`.
- Arife günleri tam iş günü sayılır [V].

### 5.3 Hak ediş — kıdeme göre [K]
4857 sayılı İş Kanunu md. 53 esas alınır. Her **tamamlanan hizmet yılı** için o yılın hakkı kazanılır:

| Tamamlanan hizmet yılı (k) | O yıl kazanılan gün |
|---|---|
| 1 – 5 (5 dahil) | 14 |
| 6 – 14 | 20 |
| 15 ve üzeri | 26 |

- `earned(hire_date, as_of) = Σ rate(k)`, k = 1 … tamamlanan_yıl_sayısı
  - Örnek: 1 yılı dolmamış → 0 · 1 yıl → 14 · 5 yıl → 70 · 6 yıl → 90 · 15 yıl → 70 + 9×20 + 26 = 276
- Hizmet yılı, `hire_date`'in yıl dönümünde dolar. 29 Şubat'ta işe girenlerin yıl dönümü artık olmayan
  yıllarda 28 Şubat kabul edilir [V].
- **[V] Kümülatif model:** Kullanılmayan izin yanmaz, devreder (Kanun izin hakkından feragati yasaklar).

### 5.4 Kalan izin hakkı
```
used      = Σ working_days  (ANNUAL ve APPROVED talepler)
pending   = Σ working_days  (ANNUAL ve PENDING_MANAGER veya PENDING_HR talepler)
adjust    = Σ LeaveBalanceAdjustment.days
remaining = earned(hire_date, bugün) + adjust − used
available = remaining − pending          ← yeni talep için kullanılabilir gün
```
- "Bugün" `Europe/Istanbul` saat dilimine göre belirlenir.
- Bakiye ekranında `earned, adjust, used, pending, remaining, available` ayrı ayrı gösterilir.
- İK, yeni sisteme geçen çalışanların önceki bakiyesini veya düzeltmeleri `LeaveBalanceAdjustment` ile girer.

### 5.5 İzin talebi doğrulamaları
1. `end_date ≥ start_date`.
2. `start_date ≥ bugün` (geçmişe dönük talep yok) [V].
3. `working_days ≥ 1`.
4. **Çakışma:** Kullanıcının `PENDING_*` veya `APPROVED` durumda olan, tarih aralığı kesişen başka bir izin
   talebi varsa → `409` [V].
5. **Bakiye (sadece ANNUAL):** `working_days ≤ available` olmalı, değilse → `422 insufficient_balance`.
6. **Son onay anında tekrar kontrol:** ANNUAL talep İK adımında onaylanırken `working_days ≤ remaining` tekrar doğrulanır
   (yani onay sonrası `remaining` negatife düşemez; arada İK negatif düzeltme yapmış olabilir).
   Yetersizse onay → `422 insufficient_balance`. Diğer bekleyen talepler bu kontrole dahil edilmez;
   onlar kendi onay anlarında aynı kontrolden geçer.
7. `EXCUSE` ve `UNPAID` türlerinde `reason` boş olamaz.
8. **[V]** Bir talep en fazla 366 takvim günü kapsayabilir → aksi halde `422 range_too_long`
   (iş günü sayımını absürt aralıklara karşı da korur; ön izleme ucu için de geçerli).

## 6. Avans kuralları [V]
- `0 < amount ≤ 100.000,00 TRY`, en fazla 2 ondalık basamak. Para birimi sabit `TRY`.
- `reason` zorunludur.
- Bir kullanıcının aynı anda en fazla **1 adet bekleyen (`PENDING_*`)** avans talebi olabilir → aksi halde `409`.
- Onay akışı izinle aynıdır (Bölüm 4, iki adımlı). Onaylanmış avans iptal edilemez. Bakiye/limit takibi yoktur.

## 7. Paneller ve ekranlar

**Tüm roller**
- Giriş ekranı
- Pano: kendi izin bakiyem (earned/used/pending/remaining/available), son taleplerim
- İzin talebi formu (tarih seçilince iş günü sayısı ön izlemesi gösterilir)
- Avans talebi formu
- Taleplerim listesi (durum filtresi, onay adımlarının geçmişi, §4'e uygunsa iptal butonu)

**Yönetici paneli** (MANAGER; İK için şirket geneli)
- Onay bekleyen talepler (izin + avans): yönetici `PENDING_MANAGER`, İK `PENDING_HR` taleplerini görür
  — onayla / gerekçeyle reddet
- Ekip üyeleri tablosu: ad, kıdem, kalan / kullanılabilir izin
- Bugün ve bu hafta izinde olanlar
- Özet sayılar: bekleyen talep sayısı, bu ay onaylanan izin günü, bekleyen avans toplamı
  - **[V]** "Bu ay onaylanan izin günü" = `APPROVED` izinlerin (tüm türler) **bu takvim ayına düşen** iş
    günleri. Ay sınırını aşan izin aylara bölünür; tamamen ay içindeki izin kayıtlı `working_days`'ini kullanır.

**İK ekranları**
- Tüm talepler (filtre: tür, durum, çalışan)
- Kullanıcı yönetimi (oluştur, düzenle, pasifleştir; rol, yönetici, işe giriş tarihi)
- Resmi tatil yönetimi
- Bakiye düzeltmesi ekleme ve geçmişi

## 8. API (özet)
Tüm uçlar `/api` altında, JSON, `Authorization: Bearer <JWT>` (login hariç).

| Metod | Yol | Rol | Açıklama |
|---|---|---|---|
| POST | `/auth/login` | herkes | e-posta + parola → JWT |
| GET | `/auth/me` | giriş yapmış | oturumdaki kullanıcı |
| GET | `/me/balance` | giriş yapmış | kendi izin bakiyesi |
| GET | `/leave-requests/preview?start_date&end_date` | giriş yapmış | iş günü ön izleme |
| POST | `/leave-requests` | giriş yapmış | izin talebi oluştur |
| GET | `/leave-requests?scope=mine\|team\|actionable\|all&status=` | rol'e göre | listele (`team`: MANAGER/HR — doğrudan bağlılar, `actionable`: şu an benim kararımı bekleyenler, `all`: HR) |
| GET | `/leave-requests/{id}` | sahibi / sahibin yöneticisi / HR | detay |
| POST | `/leave-requests/{id}/approve` | sıradaki adımın onaylayıcısı | onayla (adım duruma göre belirlenir) |
| POST | `/leave-requests/{id}/reject` | sıradaki adımın onaylayıcısı | reddet (`note` zorunlu) |
| POST | `/leave-requests/{id}/cancel` | sahibi | iptal (§4 iptal kuralları) |
| — | `/advance-requests…` | | izinle aynı desen (preview hariç) |
| GET | `/team` | MANAGER, HR | ekip üyeleri + bakiyeleri |
| GET | `/dashboard/summary` | MANAGER, HR | panel özet sayıları |
| GET/POST/PATCH | `/users`, `/users/{id}` | HR | kullanıcı yönetimi |
| GET | `/users/{id}/balance` | HR, kişinin yöneticisi | bakiye |
| GET/POST | `/users/{id}/balance-adjustments` | HR | düzeltme kayıtları |
| GET/POST/DELETE | `/holidays` | GET: herkes, yazma: HR | resmi tatiller |

**Hata kodları:** `401` kimlik yok/geçersiz · `403` yetki yok · `404` bulunamadı ·
`409` durum/çakışma ihlali · `422` doğrulama/iş kuralı ihlali (gövdede makine okunur `code` alanı).

**[V] Talep yanıtlarında `actions`:** Her talep, isteği yapan kullanıcıya göre `actions.can_decide` ve
`actions.can_cancel` alanlarını taşır. Bunlar domain kurallarıyla hesaplanır; arayüz buton gösterimi için
kuralları kendisi tekrar etmez.

## 9. Teknik gereksinimler
- `docker compose up` ile db + backend + frontend ayağa kalkar; migration'lar ve seed otomatik çalışır.
- Seed: her rolden demo kullanıcı (1 İK, 2 yönetici, 4+ çalışan, farklı kıdemlerde), 2026–2027 resmi
  tatilleri, birkaç örnek talep. Demo parolası `.env` üzerinden gelir, README'de belirtilir.
- Onay işlemi transaction içinde ve talep satırı kilitlenerek (`SELECT … FOR UPDATE`) yapılır;
  aynı talebe eşzamanlı iki karar verilemez.
- JWT süresi: 8 saat [V]. Parolalar bcrypt ile hash'lenir. Token istemcide `localStorage`'da tutulur [V]
  (basitlik için; üretimde httpOnly cookie tercih edilir). Oturum açıkken pasifleştirilen kullanıcının
  token'ı bir sonraki istekte reddedilir (401).
- Bilinmeyen e-posta ve yanlış parola aynı `401 invalid_credentials` yanıtını alır (hesap varlığı sızdırılmaz).

## 10. Test stratejisi
- **Birim (saf fonksiyon):** iş günü sayımı (hafta sonu, tatil, ay/yıl geçişi), kıdem hak edişi
  (sınır değerler: 0, 1, 5, 6, 14, 15 yıl, 29 Şubat), bakiye hesabı.
- **API/entegrasyon (pytest + gerçek PostgreSQL):** her rol için yetki matrisi (403'ler), iki adımlı durum
  geçişleri ve yanlış adımda karar (409), yöneticisiz kullanıcının doğrudan İK adımından başlaması, bakiye
  yetersizliği, çakışma, son onay sonrası bakiye düşümü, kendi talebine karar verememe, onaylı iznin
  başlangıçtan önce iptali (bakiye iadesi) ve başlangıç günü/sonrası iptal reddi, onaylı avansın iptal edilememesi.
- **Frontend birim (vitest):** form doğrulama ve kritik bileşenler.
- **E2E (Playwright):** (1) çalışan yıllık izin ister → yönetici ön onay → İK son onay → çalışanın bakiyesi
  düşer; (2) avans talebi → yönetici reddeder → çalışan gerekçeyi görür; (3) yetkisiz sayfaya erişim engellenir.

## 11. Açık sorular
_(Şu an yok. Uygulama sırasında çıkanlar buraya eklenir.)_

## 12. Değişiklik geçmişi
- **v1.3 (Aşama 8, kod incelemesi):** son aktif İK kuralı, yeniden aktifleştirmede yönetici kontrolü,
  "bu ay onaylanan izin günü" tanımı eklendi (hepsi [V]; inceleme bulgularından).
- **v1.2 (Aşama 5):** `scope=actionable`, `actions` alanı, 366 gün aralık sınırı, yönetici atama/kaldırma ve
  pasifleştirme kuralları eklendi (hepsi [V]; uygulama sırasında ortaya çıkan boşluklar).
- **v1.1:** Kullanıcı geri bildirimi → tek adımlı yönetici onayı yerine **iki adımlı Yönetici → İK onayı**
  (kullanıcı başta "sadece İK" istedi; görev metniyle çelişki bildirildi, iki adımlı akış seçildi).
  Onaylı **izin** başlangıçtan bir gün öncesine kadar iptal edilebilir; onaylı avans iptal edilemez.
- **v1.0:** İlk sürüm.
