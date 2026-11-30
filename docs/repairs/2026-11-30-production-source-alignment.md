# 美客多生产源码核对 · 2026-11-30

目标镜像为 `rehearsal-ml-sync:seller-protection-r2-20261110`。生产清单采于台北时间 16:57，含 27 个文件。以 GitHub main 的 `26ae44893c7a462a36ec8badd37147a95570813f` 为起点。

**第 0 步未通过。21 项一致，4 项不一致，2 项缺失。** 逐个候选将 CRLF 转成 LF，保留其他字节，再算 SHA-256 与生产清单比较。原始字节哈希单列以区分换行差异。每项列一个匹配来源，未通过项优先列原始哈希相符或原演练候选。

| 生产文件 | LF 核对结果 | 本机候选来源 | 生产 SHA-256（原始） | 候选 SHA-256（LF） | 候选 SHA-256（原始） |
|---|---|---|---|---|---|
| `app/__init__.py` | 一致 | `演练/ml-sync/app/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `app/advertising.py` | 一致 | `演练/ml-sync/app/advertising.py` | `d63a76db191d44b5515bc81c719ecf786d8f305a23b2dc8ccc34d05583a867c1` | `d63a76db191d44b5515bc81c719ecf786d8f305a23b2dc8ccc34d05583a867c1` | `d63a76db191d44b5515bc81c719ecf786d8f305a23b2dc8ccc34d05583a867c1` |
| `app/billing.py` | 一致 | `迁移/finance-fixes-20261102/billing.py` | `90ec53161eb29ac03a71f9e70fa607d6ede50e759cdbb630b7c87b4556eddf38` | `90ec53161eb29ac03a71f9e70fa607d6ede50e759cdbb630b7c87b4556eddf38` | `90ec53161eb29ac03a71f9e70fa607d6ede50e759cdbb630b7c87b4556eddf38` |
| `app/billing_upload.py` | 一致 | `演练/ml-sync/app/billing_upload.py` | `6f06faa49ba7c0e0e00bd1d5125fb6793f458e87a580a13d9397e8d282171fa1` | `6f06faa49ba7c0e0e00bd1d5125fb6793f458e87a580a13d9397e8d282171fa1` | `6f06faa49ba7c0e0e00bd1d5125fb6793f458e87a580a13d9397e8d282171fa1` |
| `app/billing_upload_api.py` | 一致 | `演练/ml-sync/app/billing_upload_api.py` | `cbd1fe0f8d75dbe96b4be03ff99d74ddfe21c9ff27429460bead87c61a329ef8` | `cbd1fe0f8d75dbe96b4be03ff99d74ddfe21c9ff27429460bead87c61a329ef8` | `cbd1fe0f8d75dbe96b4be03ff99d74ddfe21c9ff27429460bead87c61a329ef8` |
| `app/billing_upload_parse.py` | 一致 | `演练/ml-sync/app/billing_upload_parse.py` | `9e2d6a4fd943ca29a832b9e14018111247cba0d7c7dca617d8889944f82a8a83` | `9e2d6a4fd943ca29a832b9e14018111247cba0d7c7dca617d8889944f82a8a83` | `9e2d6a4fd943ca29a832b9e14018111247cba0d7c7dca617d8889944f82a8a83` |
| `app/cbt_ingest.py` | 一致 | `本机临时工作区/ml-cbt-full-fees-p0-20261009/app/cbt_ingest.py` | `9b18af33f1ff75158241f8f4067d550c900b1ce183f9b9f39f88b394bbb312fc` | `9b18af33f1ff75158241f8f4067d550c900b1ce183f9b9f39f88b394bbb312fc` | `781e622be104ff8e854e78a419feb53c96615ff057f8126e36a6e90abc5bbcff` |
| `app/cbt_reconcile.py` | 一致 | `演练/ml-sync/app/cbt_reconcile.py` | `51b104546ad54b1cef54fbdb137260fc4dd61b0cf5d90df3d29f13fb51b2bcce` | `51b104546ad54b1cef54fbdb137260fc4dd61b0cf5d90df3d29f13fb51b2bcce` | `51b104546ad54b1cef54fbdb137260fc4dd61b0cf5d90df3d29f13fb51b2bcce` |
| `app/company_report_index.py` | 一致 | `演练/ml-sync/app/company_report_index.py` | `1fda098cd4fa620da002dd5aebeac788085de44312645b4a151fcd07997c06d1` | `1fda098cd4fa620da002dd5aebeac788085de44312645b4a151fcd07997c06d1` | `1fda098cd4fa620da002dd5aebeac788085de44312645b4a151fcd07997c06d1` |
| `app/db.py` | 一致 | `R2/live-before/app/db.py` | `7502be7452b4cb4023ec76d31878faeef831483f909e8f79bc30363f07772249` | `7502be7452b4cb4023ec76d31878faeef831483f909e8f79bc30363f07772249` | `7502be7452b4cb4023ec76d31878faeef831483f909e8f79bc30363f07772249` |
| `app/final_billing.py` | 一致 | `演练/ml-sync/app/final_billing.py` | `7d7f88379c0f8b48d0ef7cdee4cce67caa5686dcdebb1b4a66c74ead75432f6b` | `7d7f88379c0f8b48d0ef7cdee4cce67caa5686dcdebb1b4a66c74ead75432f6b` | `7d7f88379c0f8b48d0ef7cdee4cce67caa5686dcdebb1b4a66c74ead75432f6b` |
| `app/final_reconciliation.py` | 一致 | `演练/ml-sync/app/final_reconciliation.py` | `9a3ac455240fd412e5399db6a36e0aa18c0f08f9286b03b531b354c0434906bd` | `9a3ac455240fd412e5399db6a36e0aa18c0f08f9286b03b531b354c0434906bd` | `9a3ac455240fd412e5399db6a36e0aa18c0f08f9286b03b531b354c0434906bd` |
| `app/final_review_api.py` | 一致 | `演练/ml-sync/app/final_review_api.py` | `2a63f930f1e0c4bffed83298a8d3f50a78ca6cef795f391bd1e46aa8db818039` | `2a63f930f1e0c4bffed83298a8d3f50a78ca6cef795f391bd1e46aa8db818039` | `2a63f930f1e0c4bffed83298a8d3f50a78ca6cef795f391bd1e46aa8db818039` |
| `app/intake_web/index.html` | 一致 | `演练/ml-sync/app/intake_web/index.html` | `17e8b2f09a63767921b36182b4be7da667f258230ac55a96ec29cc695d36afc9` | `17e8b2f09a63767921b36182b4be7da667f258230ac55a96ec29cc695d36afc9` | `17e8b2f09a63767921b36182b4be7da667f258230ac55a96ec29cc695d36afc9` |
| `app/intake_web/portal.js` | 一致 | `演练/ml-sync/app/intake_web/portal.js` | `5d0273ba0c8a5c76e869252367444eb1034da3cef869aaf98e54d075d6c4fdec` | `5d0273ba0c8a5c76e869252367444eb1034da3cef869aaf98e54d075d6c4fdec` | `5d0273ba0c8a5c76e869252367444eb1034da3cef869aaf98e54d075d6c4fdec` |
| `app/lingxing.py` | 一致 | `演练/ml-sync/app/lingxing.py` | `d8cdb9bfbd929c6f62889c7598247efcdba971290fd8c982578b37cd6e338b19` | `d8cdb9bfbd929c6f62889c7598247efcdba971290fd8c982578b37cd6e338b19` | `d8cdb9bfbd929c6f62889c7598247efcdba971290fd8c982578b37cd6e338b19` |
| `app/main.py` | 不一致 | `R2/candidate/main.py` | `bec19dc36f6141ca28600e16d627ac2eeee529340b6133fccde507837baeef5a` | `8a888d922b99c6e028b672b7b47a8cdcb57e7d47420dcbc78b3a0be42c377c8f` | `bec19dc36f6141ca28600e16d627ac2eeee529340b6133fccde507837baeef5a` |
| `app/meitong_cost.py` | 不一致 | `演练/ml-sync/app/meitong_cost.py` | `d69aa33ca9fc77b31a1c888c92c6e25a6bc67c654950d320b9ab10f7f06efab8` | `f598061f4bd8ed8548905eb8713bc59d645bc8a956157c7c221fb36a9b866836` | `f598061f4bd8ed8548905eb8713bc59d645bc8a956157c7c221fb36a9b866836` |
| `app/ml_close.py` | 一致 | `R2/live-before/app/ml_close.py` | `bc00898671827dd51e3b2b1011ae6eb6683db1f5381727c4f0464a0251ebfb67` | `bc00898671827dd51e3b2b1011ae6eb6683db1f5381727c4f0464a0251ebfb67` | `bc00898671827dd51e3b2b1011ae6eb6683db1f5381727c4f0464a0251ebfb67` |
| `app/monthly_jobs.py` | 一致 | `R2/live-before/app/monthly_jobs.py` | `34b1b15833c838bd90bf9560a5a9440e2cd78cae0c468a81eb829853ea2df321` | `34b1b15833c838bd90bf9560a5a9440e2cd78cae0c468a81eb829853ea2df321` | `34b1b15833c838bd90bf9560a5a9440e2cd78cae0c468a81eb829853ea2df321` |
| `app/seller_protection.py` | 一致 | `R2/candidate/seller_protection.py` | `f6386287d815169ca04d620920b55ade61cc39ab0afe98bf3c6bc8cbe3ed5d26` | `f6386287d815169ca04d620920b55ade61cc39ab0afe98bf3c6bc8cbe3ed5d26` | `f6386287d815169ca04d620920b55ade61cc39ab0afe98bf3c6bc8cbe3ed5d26` |
| `app/shipping.py` | 一致 | `演练/ml-sync/app/shipping.py` | `28bf2b866cc7e1d1d702d07545139967e67ecd155f8c2e63318a6209fc70d3c4` | `28bf2b866cc7e1d1d702d07545139967e67ecd155f8c2e63318a6209fc70d3c4` | `28bf2b866cc7e1d1d702d07545139967e67ecd155f8c2e63318a6209fc70d3c4` |
| `app/unified_report.py` | 不一致 | `R2/candidate/unified_report.py` | `81c81e1bc01f8f495cdca94c26feffdc77e2b43df1b1f3b9fcc03982586715fd` | `48df22c9a475b7fd0bf41165ba7fb562d800065b7d1584aa36d8fb38749d8835` | `81c81e1bc01f8f495cdca94c26feffdc77e2b43df1b1f3b9fcc03982586715fd` |
| `ml_compat_policy.py` | 缺失 | `—` | `d3e062723a5730dfb09e726621528a09e8e1b5f2126057a8ebc8791e871a372e` | `—` | `—` |
| `ml_target_entry.py` | 缺失 | `—` | `639a3a1ea0aae86a8a3bacb5444d46064ebdc2c1fda82f980f519ca754ddfd7a` | `—` | `—` |
| `rehearsal_entry.py` | 不一致 | `演练/ml-sync/rehearsal_entry.py` | `b179d570963577fc725b4507d34a88704a4c00b992a0de7f40aabb30f995b2e1` | `fbe96d8026d75e9671be31a640730f6a1c2deb9dfcf1eedb1830fc911bed94ed` | `b179d570963577fc725b4507d34a88704a4c00b992a0de7f40aabb30f995b2e1` |
| `requirements.txt` | 一致 | `演练/ml-sync/requirements.txt` | `6b34a96f29ab07f59844921cb95e4585fd27a200be538a0e77f1dc5dcf7f361b` | `6b34a96f29ab07f59844921cb95e4585fd27a200be538a0e77f1dc5dcf7f361b` | `6b34a96f29ab07f59844921cb95e4585fd27a200be538a0e77f1dc5dcf7f361b` |

## 来源与下一步

- “R2”对应财务发布目录 `outputs/october-profit-20261109/ml-r2-release`。“迁移”对应 `outputs/zeabur-migration-20261019`，“演练”是其中的 `service-rehearsal`。“本机临时工作区”对应 `C:/tmp`。
- 搜索范围包括可读的财务发布目录、迁移及其他工作区发布目录、相关本机工作树与脚本副本，并核对 R2 的三个发布压缩包内同名源码。缺失表示在已检查来源中未找到候选。
- `app/main.py`、`app/unified_report.py`、`rehearsal_entry.py` 原始字节哈希均与生产一致。生产清单直接对文件运行 sha256sum。候选转换换行后哈希改变，其中 main.py 的 LF 哈希与 11 月 10 日发布记录相符。现有证据足以解释这三个差异。
- `app/meitong_cost.py` 的演练副本原始与 LF 哈希都未匹配。还缺 `ml_compat_policy.py` 和 `ml_target_entry.py` 的源码。
- 由有权操作容器的同事提供上述最后三个文件，同时提供四项不一致文件的生产 LF 哈希。补齐后重新核对 27 项，再决定是否提交生产源码和实现接口。本次仅登记核对结果。
