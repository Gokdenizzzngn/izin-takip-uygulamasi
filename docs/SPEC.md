# SPEC — İzin & Talep Takip Uygulaması

> İş kuralları için tek doğru kaynak bu dosyadır. Kod bu dosyayla çelişirse kod düzeltilir.
> **[K]** = Kullanıcı kararı · **[V]** = Ajan varsayımı (kullanıcı onayına açık, değişebilir)

## 1. Amaç ve kapsam
Bir şirkette çalışanların izin ve avans taleplerini oluşturduğu, yöneticilerin onaylayıp reddettiği,
İK'nın tüm süreci izlediği bir web uygulaması.

**Kapsam içi:** Rol bazlı giriş, izin talebi, avans talebi, onay/red akışı, kalan izin hesabı,
yönetici paneli, İK yönetim ekranları (kullanıcı, tatil, bakiye düzeltmesi), birim + E2E testler,
`docker compose up` ile tek adımda çalışma.

**Kapsam dışı [V]:** Yarım gün / saatlik izin, e-posta bildirimi, çok adımlı (yönetici → İK) onay,
bordro entegrasyonu, avans geri ödeme takibi, dosya eki, çoklu şirket, yaşa bağlı ek izin hakkı,
arife günlerinin yarım gün sayılması.

## 2. Roller ve yetkiler

| Yetki | Çalışan | Yönetici | İK |
|---|:-:|:-:|:-:|
| Kendi izin/avans talebini oluşturma, görme, iptal (beklemedeyken) | ✓ | ✓ | ✓ |
| Kendi kalan izin hakkını görme | ✓ | ✓ | ✓ |
| Doğrudan bağlı çalışanlarının taleplerini görme | – | ✓ | ✓ |
| Doğrudan bağlı çalışanlarının taleplerini onaylama/reddetme | – | ✓ | – * |
| Ekip paneli (bekleyen talepler, ekip bakiyeleri, izindekiler) | – | ✓ | ✓ (tüm şirket) |
| Tüm talepleri görme | – | – | ✓ |
| Kullanıcı oluşturma/düzenleme (rol, yönetici, işe giriş tarihi, aktiflik) | – | – | ✓ |
| Resmi tatil yönetimi | – | – | ✓ |
| İzin bakiyesi düzeltmesi (devir/manuel düzeltme kaydı) | – | – | ✓ |

\* **[V] Onaylayıcı kuralı:** Bir talebi, talep sahibinin `manager_id` alanındaki kullanıcı onaylar.
Talep sahibinin yöneticisi yoksa (örn. en üst yönetici, İK sorumlusu) talebi **herhangi bir İK kullanıcısı** onaylar.
**Hiç kimse kendi talebini onaylayamaz/reddedemez.**

- Yönetici de bir çalışandır; kendi talepleri kendi yöneticisine gider.
- Yönetici yalnızca **doğrudan** bağlı çalışanları görür (alt kademeler kapsam dışı) [V].
- Yetkilendirme her endpoint'te sunucu tarafında yapılır. Yetkisi olmayan kaynağa erişim → `403`.

## 3. Veri modeli (özet)

**User**
`id, email (unique), full_name, password_hash, role (EMPLOYEE|MANAGER|HR), manager_id (nullable → User),
hire_date (date), is_active, created_at`
- `manager_id` döngü oluşturamaz; kullanıcı kendi yöneticisi olamaz.
- Pasif (`is_active=false`) kullanıcı giriş yapamaz.

**LeaveRequest**
`id, user_id, leave_type (ANNUAL|EXCUSE|UNPAID), start_date, end_date, working_days, reason,
status, decided_by_id, decided_at, decision_note, created_at, updated_at`

**AdvanceRequest**
`id, user_id, amount NUMERIC(12,2), currency ('TRY'), reason, status, decided_by_id, decided_at,
decision_note, created_at, updated_at`

**PublicHoliday**
`id, date (unique), name`

**LeaveBalanceAdjustment** (İK manuel düzeltme kaydı)
`id, user_id, days (pozitif/negatif tam sayı), note (zorunlu), created_by_id, created_at`

## 4. Talep durum akışı (izin ve avans için ortak)

```
            ┌──────────► APPROVED   (onaylayıcı)
PENDING ────┼──────────► REJECTED   (onaylayıcı, gerekçe zorunlu)
            └──────────► CANCELLED  (talep sahibi)
```
- Sadece `PENDING` durumundaki talep onaylanabilir, reddedilebilir veya iptal edilebilir.
  Diğer durumlardaki talebe bu işlemler → `409 Conflict`.
- **[V]** Onaylanmış talep iptal edilemez (kapsam dışı; gerekirse İK bakiye düzeltmesiyle telafi eder).
- Reddetmede `decision_note` (gerekçe) zorunludur; onayda isteğe bağlıdır.
- Karar verildiğinde `decided_by_id`, `decided_at` kaydedilir.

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
pending   = Σ working_days  (ANNUAL ve PENDING talepler)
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
4. **Çakışma:** Kullanıcının `PENDING` veya `APPROVED` durumda olan, tarih aralığı kesişen başka bir izin talebi
   varsa → `409` [V].
5. **Bakiye (sadece ANNUAL):** `working_days ≤ available` olmalı, değilse → `422 insufficient_balance`.
6. **Onay anında tekrar kontrol:** ANNUAL talep onaylanırken `working_days ≤ remaining` tekrar doğrulanır
   (yani onay sonrası `remaining` negatife düşemez; arada İK negatif düzeltme yapmış olabilir).
   Yetersizse onay → `422 insufficient_balance`. Diğer bekleyen talepler bu kontrole dahil edilmez;
   onlar kendi onay anlarında aynı kontrolden geçer.
7. `EXCUSE` ve `UNPAID` türlerinde `reason` boş olamaz.

## 6. Avans kuralları [V]
- `0 < amount ≤ 100.000,00 TRY`, en fazla 2 ondalık basamak. Para birimi sabit `TRY`.
- `reason` zorunludur.
- Bir kullanıcının aynı anda en fazla **1 adet `PENDING`** avans talebi olabilir → aksi halde `409`.
- Onay akışı izinle aynıdır (Bölüm 4). Bakiye/limit takibi yoktur.

## 7. Paneller ve ekranlar

**Tüm roller**
- Giriş ekranı
- Pano: kendi izin bakiyem (earned/used/pending/remaining/available), son taleplerim
- İzin talebi formu (tarih seçilince iş günü sayısı ön izlemesi gösterilir)
- Avans talebi formu
- Taleplerim listesi (durum filtresi, beklemedeyken iptal)

**Yönetici paneli** (MANAGER; İK için şirket geneli)
- Onay bekleyen talepler (izin + avans) — onayla / gerekçeyle reddet
- Ekip üyeleri tablosu: ad, kıdem, kalan / kullanılabilir izin
- Bugün ve bu hafta izinde olanlar
- Özet sayılar: bekleyen talep sayısı, bu ay onaylanan izin günü, bekleyen avans toplamı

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
| GET | `/leave-requests?scope=mine\|team\|all&status=` | rol'e göre | listele (`team`: MANAGER/HR, `all`: HR) |
| GET | `/leave-requests/{id}` | sahibi / onaylayıcı / HR | detay |
| POST | `/leave-requests/{id}/approve` | onaylayıcı | onayla |
| POST | `/leave-requests/{id}/reject` | onaylayıcı | reddet (`decision_note` zorunlu) |
| POST | `/leave-requests/{id}/cancel` | sahibi | iptal |
| — | `/advance-requests…` | | izinle aynı desen (preview hariç) |
| GET | `/team` | MANAGER, HR | ekip üyeleri + bakiyeleri |
| GET | `/dashboard/summary` | MANAGER, HR | panel özet sayıları |
| GET/POST/PATCH | `/users`, `/users/{id}` | HR | kullanıcı yönetimi |
| GET | `/users/{id}/balance` | HR, kişinin yöneticisi | bakiye |
| GET/POST | `/users/{id}/balance-adjustments` | HR | düzeltme kayıtları |
| GET/POST/DELETE | `/holidays` | GET: herkes, yazma: HR | resmi tatiller |

**Hata kodları:** `401` kimlik yok/geçersiz · `403` yetki yok · `404` bulunamadı ·
`409` durum/çakışma ihlali · `422` doğrulama/iş kuralı ihlali (gövdede makine okunur `code` alanı).

## 9. Teknik gereksinimler
- `docker compose up` ile db + backend + frontend ayağa kalkar; migration'lar ve seed otomatik çalışır.
- Seed: her rolden demo kullanıcı (1 İK, 2 yönetici, 4+ çalışan, farklı kıdemlerde), 2026–2027 resmi
  tatilleri, birkaç örnek talep. Demo parolası `.env` üzerinden gelir, README'de belirtilir.
- Onay işlemi transaction içinde ve talep satırı kilitlenerek (`SELECT … FOR UPDATE`) yapılır;
  aynı talebe eşzamanlı iki karar verilemez.
- JWT süresi: 8 saat [V]. Parolalar bcrypt ile hash'lenir.

## 10. Test stratejisi
- **Birim (saf fonksiyon):** iş günü sayımı (hafta sonu, tatil, ay/yıl geçişi), kıdem hak edişi
  (sınır değerler: 0, 1, 5, 6, 14, 15 yıl, 29 Şubat), bakiye hesabı.
- **API/entegrasyon (pytest + gerçek PostgreSQL):** her rol için yetki matrisi (403'ler), durum geçişleri
  (409'lar), bakiye yetersizliği, çakışma, onay sonrası bakiye düşümü, kendi talebini onaylayamama.
- **Frontend birim (vitest):** form doğrulama ve kritik bileşenler.
- **E2E (Playwright):** (1) çalışan yıllık izin ister → yönetici onaylar → çalışanın bakiyesi düşer;
  (2) avans talebi → yönetici reddeder → çalışan gerekçeyi görür; (3) yetkisiz sayfaya erişim engellenir.

## 11. Açık sorular
_(Şu an yok. Uygulama sırasında çıkanlar buraya eklenir.)_
