# 美客多生产源码核对 · 2026-11-30

生产镜像 `rehearsal-ml-sync:seller-protection-r2-20261110`。26/26 项在工作树逐文件重算 SHA-256，与生产清单逐字节一致。仅当原始候选不匹配且转换换行后完全匹配时采用 LF。

| 文件 | 本机来源 | 工作树与生产共同 SHA-256 |
|---|---|---|
| `app/__init__.py` | `演练/ml-sync/app/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `app/advertising.py` | `演练/ml-sync/app/advertising.py` | `d63a76db191d44b5515bc81c719ecf786d8f305a23b2dc8ccc34d05583a867c1` |
| `app/billing.py` | `迁移/finance-fixes-20261102/billing.py` | `90ec53161eb29ac03a71f9e70fa607d6ede50e759cdbb630b7c87b4556eddf38` |
| `app/billing_upload.py` | `演练/ml-sync/app/billing_upload.py` | `6f06faa49ba7c0e0e00bd1d5125fb6793f458e87a580a13d9397e8d282171fa1` |
| `app/billing_upload_api.py` | `演练/ml-sync/app/billing_upload_api.py` | `cbd1fe0f8d75dbe96b4be03ff99d74ddfe21c9ff27429460bead87c61a329ef8` |
| `app/billing_upload_parse.py` | `演练/ml-sync/app/billing_upload_parse.py` | `9e2d6a4fd943ca29a832b9e14018111247cba0d7c7dca617d8889944f82a8a83` |
| `app/cbt_ingest.py` | `本机临时工作区/ml-cbt-full-fees-p0-20261009/app/cbt_ingest.py` | `9b18af33f1ff75158241f8f4067d550c900b1ce183f9b9f39f88b394bbb312fc` |
| `app/cbt_reconcile.py` | `演练/ml-sync/app/cbt_reconcile.py` | `51b104546ad54b1cef54fbdb137260fc4dd61b0cf5d90df3d29f13fb51b2bcce` |
| `app/company_report_index.py` | `演练/ml-sync/app/company_report_index.py` | `1fda098cd4fa620da002dd5aebeac788085de44312645b4a151fcd07997c06d1` |
| `app/db.py` | `R2/live-before/app/db.py` | `7502be7452b4cb4023ec76d31878faeef831483f909e8f79bc30363f07772249` |
| `app/final_billing.py` | `演练/ml-sync/app/final_billing.py` | `7d7f88379c0f8b48d0ef7cdee4cce67caa5686dcdebb1b4a66c74ead75432f6b` |
| `app/final_reconciliation.py` | `演练/ml-sync/app/final_reconciliation.py` | `9a3ac455240fd412e5399db6a36e0aa18c0f08f9286b03b531b354c0434906bd` |
| `app/final_review_api.py` | `演练/ml-sync/app/final_review_api.py` | `2a63f930f1e0c4bffed83298a8d3f50a78ca6cef795f391bd1e46aa8db818039` |
| `app/intake_web/index.html` | `演练/ml-sync/app/intake_web/index.html` | `17e8b2f09a63767921b36182b4be7da667f258230ac55a96ec29cc695d36afc9` |
| `app/intake_web/portal.js` | `演练/ml-sync/app/intake_web/portal.js` | `5d0273ba0c8a5c76e869252367444eb1034da3cef869aaf98e54d075d6c4fdec` |
| `app/lingxing.py` | `演练/ml-sync/app/lingxing.py` | `d8cdb9bfbd929c6f62889c7598247efcdba971290fd8c982578b37cd6e338b19` |
| `app/main.py` | `R2/candidate/main.py` | `bec19dc36f6141ca28600e16d627ac2eeee529340b6133fccde507837baeef5a` |
| `app/ml_close.py` | `R2/live-before/app/ml_close.py` | `bc00898671827dd51e3b2b1011ae6eb6683db1f5381727c4f0464a0251ebfb67` |
| `app/monthly_jobs.py` | `R2/live-before/app/monthly_jobs.py` | `34b1b15833c838bd90bf9560a5a9440e2cd78cae0c468a81eb829853ea2df321` |
| `app/seller_protection.py` | `R2/candidate/seller_protection.py` | `f6386287d815169ca04d620920b55ade61cc39ab0afe98bf3c6bc8cbe3ed5d26` |
| `app/shipping.py` | `演练/ml-sync/app/shipping.py` | `28bf2b866cc7e1d1d702d07545139967e67ecd155f8c2e63318a6209fc70d3c4` |
| `app/unified_report.py` | `R2/candidate/unified_report.py` | `81c81e1bc01f8f495cdca94c26feffdc77e2b43df1b1f3b9fcc03982586715fd` |
| `ml_compat_policy.py` | `prod-files/ml_compat_policy.py` | `d3e062723a5730dfb09e726621528a09e8e1b5f2126057a8ebc8791e871a372e` |
| `ml_target_entry.py` | `prod-files/ml_target_entry.py` | `639a3a1ea0aae86a8a3bacb5444d46064ebdc2c1fda82f980f519ca754ddfd7a` |
| `rehearsal_entry.py` | `演练/ml-sync/rehearsal_entry.py` | `b179d570963577fc725b4507d34a88704a4c00b992a0de7f40aabb30f995b2e1` |
| `requirements.txt` | `演练/ml-sync/requirements.txt` | `6b34a96f29ab07f59844921cb95e4585fd27a200be538a0e77f1dc5dcf7f361b` |

## 单列美通成本文件

`app/meitong_cost.py` 生产版已核对哈希但未提交；与 main 的差异是 MEITONG_BASE、重定向保护、领星令牌过期时间这三处；硬编码密钥需 Frankie 另行处理。生产 SHA-256 为 `d69aa33ca9fc77b31a1c888c92c6e25a6bc67c654950d320b9ab10f7f06efab8`。

## 清单之外保留的仓库文件

- `.codex/plan/decision-log.md`
- `.codex/plan/lessons.md`
- `.codex/plan/progress.md`
- `.codex/plan/task_plan.md`
- `.env.example`
- `.gitignore`
- `AGENTS.md`
- `CONTEXT.md`
- `Dockerfile`
- `README.md`
- `docs/adr/0001-financial-api-fail-closed.md`
- `docs/adr/0002-unified-report-erp-display-mapping.md`
- `docs/agents/domain.md`
- `docs/agents/issue-tracker.md`
- `docs/agents/triage-labels.md`
- `docs/repairs/2026-09-07-monthly-period-safety.md`
- `docs/repairs/2026-09-09-finance-review-entry.md`
- `docs/repairs/2026-09-10-finance-revision-formula.md`
- `docs/repairs/2026-09-11-billing-upload-test.md`
- `docs/repairs/2026-09-11-final-billing-intake.md`
- `docs/repairs/2026-09-14-feishu-numeric-readback.md`
- `docs/repairs/2026-09-14-ml-confirmation-identity-gate.md`
- `docs/repairs/2026-10-09-cbt-full-fees.md`
- `docs/repairs/2026-10-09-local-billing-page-retry.md`
- `docs/repairs/2026-10-09-local-september-billing-fees.md`
- `docs/repairs/2026-10-09-september-store-coverage-gate.md`
- `docs/repairs/2026-10-09-september-system.md`
- `docs/repairs/2026-11-30-production-source-alignment.md`
- `docs/superpowers/specs/2026-09-11-ml-billing-upload-design.md`
- `ops/repair_ml_monthly_workflows.py`
- `ops/restore_september_monthly.py`
- `ops/update_ml_close_workflows.ps1`
- `ops/update_ml_close_workflows.py`
- `scripts/run_tests_offline.py`
- `tests/__init__.py`
- `tests/test_advertising_safety.py`
- `tests/test_billing_adjustments.py`
- `tests/test_billing_upload.py`
- `tests/test_cbt_ingest.py`
- `tests/test_cbt_reconcile.py`
- `tests/test_company_report_index.py`
- `tests/test_final_billing.py`
- `tests/test_final_reconciliation.py`
- `tests/test_final_review_api.py`
- `tests/test_lingxing_products.py`
- `tests/test_ml_confirmation_identity_gate.py`
- `tests/test_ml_ops_card_version_binding.py`
- `tests/test_month_backfill.py`
- `tests/test_monthly_cost_safety.py`
- `tests/test_monthly_jobs.py`
- `tests/test_operating_close_ledger.py`
- `tests/test_report_format_revision.py`
- `tests/test_report_style_compatibility.py`
- `tests/test_september_system.py`
- `tests/test_shipping_safety.py`
- `tests/test_unified_report.py`
- `tests/test_workflow_repairs.py`
