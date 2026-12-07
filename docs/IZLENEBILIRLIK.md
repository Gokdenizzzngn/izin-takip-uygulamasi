# SPEC ↔ Test izlenebilirliği

Her SPEC kuralının hangi otomatik testle doğrulandığı. **[K]** kullanıcı kararı, **[V]** ajan varsayımı.
Tablodaki her test adı, tablo üretilirken depodaki test dosyalarında aranıp doğrulandı (olmayan bir teste
referans verilemez). Backend testleri `backend/tests/` altında, `test_api_refuses_employee_even_without_the_ui`
ise E2E testidir (`e2e/tests/`).

Ek güvence: `backend/scripts/mutation_check.py` kurallara 47 bilinçli hata enjekte eder (domain 26, servis/API 21);
hepsi testlerce yakalanıyor.
## §2 Roller ve yetkiler

| Kural | Testler |
|---|---|
| [K] İki adım: yönetici ön onay → İK son onay; APPROVED yalnızca İK adımında | `test_create_and_full_approval` (test_advance_api.py)<br>`test_manager_approval_moves_request_to_hr` (test_workflow.py)<br>`test_hr_approval_is_final` (test_workflow.py)<br>`test_manager_cannot_give_the_final_approval` (test_leave_api.py) |
| [V] Yöneticisi olmayanın talebi doğrudan İK adımında başlar | `test_request_of_user_without_manager_starts_at_hr_step` (test_workflow.py)<br>`test_manager_advance_goes_straight_to_hr` (test_advance_api.py) |
| [V] Kimse kendi talebine karar veremez (İK dahil; başka İK karar verir) | `test_nobody_decides_their_own_request_even_hr` (test_workflow.py)<br>`test_hr_cannot_approve_own_request_but_another_hr_can` (test_leave_api.py)<br>`test_another_hr_user_decides_an_hr_users_request` (test_workflow.py)<br>`test_hr_does_not_see_own_request_as_actionable` (test_leave_api.py) |
| [V] Yönetici yalnızca doğrudan bağlılarını görür | `test_manager_sees_only_direct_reports_with_balances` (test_team_api.py)<br>`test_manager_sees_only_direct_reports_not_the_level_below` (test_team_api.py)<br>`test_who_can_see_a_request` (test_leave_api.py) |
| Yetki sunucuda; yetkisiz kaynak → 403 | `test_require_roles_matrix` (test_auth.py)<br>`test_non_approvers_get_403` (test_leave_api.py)<br>`test_list_scope_permissions` (test_leave_api.py)<br>`test_user_admin_is_hr_only` (test_admin_api.py)<br>`test_api_refuses_employee_even_without_the_ui` (test_access_control.py) |

## §3 Veri modeli / kullanıcı kuralları

| Kural | Testler |
|---|---|
| manager_id döngü yok, kendi yöneticisi olamaz (422 manager_cycle) | `test_manager_chain_cannot_form_a_cycle` (test_admin_api.py)<br>`test_user_cannot_be_their_own_manager` (test_admin_api.py)<br>`test_db_rejects_self_manager` (test_smoke.py) |
| Pasif kullanıcı giriş yapamaz; oturumdayken pasifleşen 401 alır | `test_inactive_user_cannot_log_in` (test_auth.py)<br>`test_user_deactivated_after_login_loses_access` (test_auth.py)<br>`test_deactivated_user_loses_access` (test_admin_api.py) |
| [V] Yönetici yalnızca aktif MANAGER/HR olabilir (422 invalid_manager) | `test_manager_must_be_an_active_manager_or_hr` (test_admin_api.py) |
| [V] Aktif çalışanı olan pasifleştirilemez / düşürülemez (409 has_active_reports) | `test_manager_with_active_reports_cannot_be_deactivated_or_demoted` (test_admin_api.py) |
| [V] Yönetici kaldırılınca PENDING_MANAGER → PENDING_HR; değişince yeni yöneticiye | `test_removing_a_manager_hands_waiting_requests_to_hr` (test_admin_api.py)<br>`test_changing_manager_moves_the_decision_to_the_new_manager` (test_admin_api.py) |
| [V] Yeniden aktifleştirmede yönetici tekrar doğrulanır | `test_reactivated_user_cannot_keep_a_manager_who_can_no_longer_approve` (test_admin_api.py) |
| [V] En az bir aktif İK kalır (409 last_active_hr) | `test_the_last_active_hr_cannot_be_deactivated_or_demoted` (test_admin_api.py)<br>`test_inactive_hr_does_not_count_as_remaining_hr` (test_admin_api.py) |

## §4 Durum akışı ve iptal

| Kural | Testler |
|---|---|
| Yanlış adımda / sonuçlanmış talebe karar → 409; onaylayıcı olmayan → 403 | `test_hr_cannot_skip_the_manager_step` (test_leave_api.py, test_workflow.py)<br>`test_manager_cannot_decide_the_hr_step` (test_workflow.py)<br>`test_decided_request_cannot_be_decided_again` (test_leave_api.py)<br>`test_finished_requests_cannot_be_decided` (test_workflow.py)<br>`test_unrelated_employee_cannot_decide_anything` (test_workflow.py)<br>`test_other_team_manager_cannot_decide` (test_advance_api.py) |
| İK aynı zamanda yöneticiyse iki adıma da (sırayla) karar verir | `test_hr_user_who_is_also_the_owners_manager_can_decide_both_steps` (test_workflow.py) |
| Red notu zorunlu, onayda isteğe bağlı | `test_rejection_requires_a_note` (test_workflow.py)<br>`test_rejection_requires_a_note_and_releases_the_days` (test_leave_api.py)<br>`test_reject_without_body_is_a_validation_error` (test_leave_api.py) |
| Bekleyen talep sahibince iptal edilebilir; yalnızca sahibi | `test_owner_can_cancel_pending_requests` (test_workflow.py)<br>`test_owner_cancels_a_pending_request` (test_leave_api.py)<br>`test_only_the_owner_can_cancel` (test_leave_api.py, test_workflow.py) |
| [K] Onaylı izin başlangıçtan bir gün öncesine kadar iptal; günler geri döner | `test_approved_leave_can_be_cancelled_until_the_day_before_it_starts` (test_workflow.py)<br>`test_approved_future_leave_can_be_cancelled_and_days_return` (test_leave_api.py)<br>`test_approved_leave_cannot_be_cancelled_on_or_after_start` (test_workflow.py)<br>`test_approved_leave_starting_today_cannot_be_cancelled` (test_leave_api.py) |
| [K] Onaylı avans iptal edilemez | `test_approved_advance_cannot_be_cancelled` (test_workflow.py)<br>`test_pending_advance_can_be_cancelled_but_approved_cannot` (test_advance_api.py) |
| REJECTED / CANCELLED iptal edilemez (409) | `test_finished_requests_cannot_be_cancelled` (test_workflow.py) |

## §5 İzin kuralları

| Kural | Testler |
|---|---|
| [K] Türler: yalnızca ANNUAL bakiyeden düşer | `test_non_annual_leave_never_touches_the_balance` (test_leave_api.py)<br>`test_non_annual_leave_ignores_balance` (test_requests.py)<br>`test_annual_leave_beyond_balance_is_rejected_but_excuse_is_not` (test_leave_api.py) |
| [K] İş günü = hafta sonu ve resmi tatil hariç, sunucuda hesaplanır | `test_weekends_are_excluded` (test_working_days.py)<br>`test_public_holidays_on_weekdays_are_excluded` (test_working_days.py)<br>`test_holiday_on_a_weekend_is_not_subtracted_twice` (test_working_days.py)<br>`test_range_across_month_and_year_boundaries` (test_working_days.py)<br>`test_create_counts_working_days_on_the_server` (test_leave_api.py)<br>`test_client_cannot_choose_working_days` (test_leave_api.py)<br>`test_preview_counts_working_days_with_holidays` (test_leave_api.py) |
| [V] Tatil listesi sonradan değişse de mevcut talebin gün sayısı sabit | `test_existing_request_keeps_its_day_count_when_holidays_change` (test_leave_api.py) |
| working_days = 0 → 422 | `test_leave_without_working_days_is_rejected` (test_requests.py) |
| [K] Kıdeme göre hak ediş 14/20/26, kümülatif; 29 Şubat | `test_annual_rate_by_service_year` (test_entitlement.py)<br>`test_earned_days_is_cumulative` (test_entitlement.py)<br>`test_completed_service_years_change_on_the_anniversary` (test_entitlement.py)<br>`test_feb_29_hire_anniversary_is_feb_28_in_common_years` (test_entitlement.py)<br>`test_earned_days_does_not_grow_before_the_anniversary` (test_entitlement.py) |
| Bakiye formülü (used / pending / adjust / remaining / available) | `test_used_and_pending_reduce_balance_differently` (test_balance.py)<br>`test_adjustments_add_or_subtract` (test_balance.py)<br>`test_creation_reserves_days_as_pending` (test_leave_api.py)<br>`test_full_two_step_approval_moves_days_from_pending_to_used` (test_leave_api.py)<br>`test_hr_adjustment_changes_the_balance_and_is_audited` (test_admin_api.py) |
| end ≥ start; geçmişe dönük yok; bugün başlayabilir | `test_end_before_start_is_rejected` (test_requests.py, test_working_days.py)<br>`test_leave_in_the_past_is_rejected` (test_requests.py)<br>`test_leave_may_start_today` (test_requests.py)<br>`test_invalid_dates_are_rejected` (test_leave_api.py) |
| [V] Çakışan bekleyen/onaylı izin → 409 | `test_overlapping_leave_is_a_conflict` (test_requests.py)<br>`test_overlapping_leave_is_rejected` (test_leave_api.py)<br>`test_cancelled_or_rejected_leave_does_not_block_new_dates` (test_leave_api.py)<br>`test_ranges_overlap_is_inclusive` (test_requests.py) |
| ANNUAL: working_days ≤ available (422 insufficient_balance) | `test_annual_leave_beyond_available_balance_is_rejected` (test_requests.py)<br>`test_annual_leave_using_exactly_the_available_balance_passes` (test_requests.py)<br>`test_pending_requests_reduce_what_can_be_requested` (test_leave_api.py) |
| Son onayda bakiye tekrar kontrol | `test_final_approval_rechecks_balance` (test_leave_api.py)<br>`test_balance_check_at_final_approval` (test_requests.py) |
| EXCUSE / UNPAID gerekçe zorunlu | `test_excuse_and_unpaid_leave_need_a_reason` (test_requests.py)<br>`test_excuse_leave_requires_a_reason` (test_leave_api.py) |
| [V] En fazla 366 takvim günü (ön izleme dahil) | `test_date_range_longer_than_366_days_is_rejected` (test_requests.py)<br>`test_date_range_up_to_366_days_is_allowed` (test_requests.py)<br>`test_preview_rejects_absurd_ranges` (test_leave_api.py) |

## §6 Avans

| Kural | Testler |
|---|---|
| [V] 0 < tutar ≤ 100.000,00, 2 ondalık | `test_invalid_advance_amounts_are_rejected` (test_requests.py)<br>`test_invalid_amounts` (test_advance_api.py)<br>`test_non_numeric_amounts_fail_validation` (test_advance_api.py)<br>`test_valid_advance_passes` (test_requests.py) |
| Gerekçe zorunlu | `test_advance_needs_a_reason` (test_requests.py)<br>`test_reason_is_required` (test_advance_api.py) |
| [V] Aynı anda tek bekleyen avans (409) | `test_only_one_pending_advance_at_a_time` (test_advance_api.py, test_requests.py) |

## §7 Paneller

| Kural | Testler |
|---|---|
| Yönetici paneli: bekleyenler, özet, izindekiler, ekip bakiyeleri | `test_dashboard_summary_for_manager` (test_team_api.py)<br>`test_dashboard_week_excludes_leave_outside_this_week` (test_team_api.py)<br>`test_actionable_count_differs_by_role` (test_team_api.py)<br>`test_actionable_list_matches_can_decide` (test_leave_api.py)<br>`test_hr_sees_every_active_user` (test_team_api.py)<br>`test_employee_cannot_see_team` (test_team_api.py) |
| [V] "Bu ay onaylanan izin günü" aya düşen günler | `test_monthly_approved_days_count_only_days_inside_the_month` (test_team_api.py)<br>`test_leave_crossing_the_period_counts_only_days_inside` (test_working_days.py) |
| [V] actions.can_decide / can_cancel izleyiciye göre | `test_actions_reflect_the_viewer` (test_leave_api.py) |

## §8–9 API ve teknik

| Kural | Testler |
|---|---|
| Tek tip hata gövdesi {code, message} | `test_login_validation_error_uses_uniform_error_shape` (test_auth.py)<br>`test_holiday_year_out_of_range_is_a_validation_error_not_a_crash` (test_admin_api.py) |
| Kimlik yok / geçersiz → 401 | `test_endpoints_require_authentication` (test_leave_api.py)<br>`test_me_rejects_missing_or_malformed_token` (test_auth.py)<br>`test_me_rejects_expired_token` (test_auth.py)<br>`test_me_rejects_token_signed_with_another_secret` (test_auth.py)<br>`test_require_roles_without_token_is_401_not_403` (test_auth.py) |
| Bilinmeyen e-posta ve yanlış parola aynı 401 | `test_wrong_password_and_unknown_email_give_the_same_401` (test_auth.py) |
| Tatil: herkes okur, yalnızca İK yazar | `test_everyone_can_list_holidays_but_only_hr_can_change_them` (test_admin_api.py)<br>`test_hr_manages_holidays_and_they_affect_day_counts` (test_admin_api.py) |
| Seed: her rolden kullanıcı, idempotent, örnek talepler geçerli | `test_seed_is_idempotent_and_links_managers` (test_smoke.py)<br>`test_sample_requests_are_valid_whatever_weekday_the_seed_runs` (test_smoke.py) |
| Gizli bilgi kodda yok; JWT secret zorunlu | `test_settings_have_no_secret_defaults` (test_config.py)<br>`test_app_refuses_to_start_without_a_jwt_secret` (test_config.py)<br>`test_short_jwt_secret_is_rejected` (test_config.py) |
| Domain katmanı altyapıdan bağımsız | `test_domain_module_does_not_import_infrastructure` (test_architecture.py) |

## Arayüz (vitest) ve uçtan uca (Playwright)

| Kural | Testler |
|---|---|
| §7 Rol menüleri, URL ile yetkisiz sayfa engeli, çıkışta önceki kullanıcının sayfasına gitmeme | `frontend/src/App.test.tsx`, `App.logout.test.tsx`, E2E `test_access_control.py` |
| §7 İzin formu: sunucudan iş günü ön izlemesi, bakiye aşımı uyarısı, gerekçe zorunluluğu, API hata mesajı | `components/LeaveForm.test.tsx` |
| §4 Red gerekçesi zorunlu (boşluk sayılmaz, 1000 karakter sınırı) | `components/DecisionControls.test.tsx`, E2E `test_advance_flow.py` |
| §8 Butonlar yalnızca API'nin `actions` alanına göre; iptal onayı | `components/RequestList.test.tsx` |
| §7 Taleplerim durum filtresi | `pages/MyRequestsPage.test.tsx` |
| §7 Yönetici paneli: bekleyenler, özet, izindekiler, ekip bakiyesi (kalan/kullanılabilir) | `pages/ManagerPanelPage.test.tsx` |
| §3, §7 İK kullanıcı yönetimi: atanabilir yöneticiler, döngü hatası, mevcut geçersiz yöneticinin gösterimi, işe giriş tarihi düzeltme | `components/hr/UsersAdmin.test.tsx` |
| §5.4 Zaman damgaları İstanbul gününe göre; Türkçe tutar yazımı ("2.500,50") | `lib/format.test.ts` |
| Oturum: 401'de token silinir, sunucu hatasında (502/500) korunur | `auth/AuthProvider.test.tsx` |
| §10 E2E (1) yıllık izin → yönetici → İK → bakiye tam olarak düşer | E2E `test_leave_flow.py` |
| §10 E2E (2) avans → gerekçeli red → çalışan gerekçeyi görür | E2E `test_advance_flow.py` |
| §10 E2E (3) yetkisiz sayfa ve doğrudan API çağrısı engellenir | E2E `test_access_control.py` |

## Bilinen boşluklar (otomatik testi olmayanlar)

- **§9 Eşzamanlı yazımlar (`SELECT … FOR UPDATE`):** talep oluşturma ve son onaydaki kullanıcı kilidi, Aşama 5'te
  gerçek sunucuya paralel isteklerle deneyle doğrulandı (kilitsiz 10/10 turda bakiye aşıldı, kilitli 0/10).
  Test fikstürleri geri alınan bir transaction içinde çalıştığı için ikinci bir bağlantı veriyi göremiyor; bu yüzden
  otomatik yarış testi yok. Bakiye düzeltmesine Aşama 8'de eklenen kilit ve talep satırı kilidi deneyle de sınanmadı
  (aynı `lock_user` / `with_for_update` mekanizması).
- **§9 JWT süresi 8 saat:** süre dolmuş token reddi test ediliyor; 8 saatlik varsayılan değerin kendisi test edilmiyor.
- **§5.2 tatil değişikliği** ve **§2 alt kademe görünmezliği** testleri Aşama 8'de eklendi ve ilk çalıştırmada geçti:
  yeni bir hata bulmadılar, mevcut davranışı koruma altına alıyorlar.
