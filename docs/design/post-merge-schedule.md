# 設計：自動合併後核對與落後分支

`GITHUB_TOKEN` 自動 squash 合併不會觸發 `push` workflow，合併後核對與回退不會跑。另：strict 保護下落後 PR 會停在 BEHIND。

## 目標

自動合併入 `main` 之後，仍要核對最新提交（`verify-main`）；已核對過就不要重複回退。核對失敗仍嘗試回復；開 revert PR 不算回退完成。落後的非 draft PR 盡量自動更新分支，不請 Keith；更新後舊 SHA 審查不算。

## 非目標

不改 repo 設定；不合併本 PR；不動 draft #1、#2；不沿用舊 SHA 的獨立審查；不把 revert PR 當成回退完成。

## 一頁介面流程

1. 閘門開啟 auto-merge；若 `mergeable_state=behind`，先 `update-branch`，留言說明舊審查不算，等待新 head 的獨立審查。
2. `GITHUB_TOKEN` 合併後沒有 push。`post-merge-verify` 以 schedule／workflow_dispatch 核對 `main` 最新 SHA。
3. 該 SHA 已有成功 `verify-main`，或已有完成的 `rollback`／revert，則 skip。
4. 否則跑測試與機械檢查。失敗則 revert 並嘗試推 `main`；推唔出就開 revert PR 並標明未完成，同一 SHA 不再開第二次。

## 資料與元件變更

- `.github/workflows/post-merge-verify.yml`：`schedule`、`workflow_dispatch`、skip、concurrency。
- `scripts/verify_skip.py`、`scripts/pr_behind.py`、`scripts/merge_gate.py`、`scripts/rollback_main.py`。
- `docs/merge-gate.md`。不改 repo 設定。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| 核對 skip | 已成功 verify 或已 rollback／revert → 不再核對、不再回退 | 120 |
| schedule 核對 | 不依賴該次 push；檢查名稱 `verify-main`／`rollback` | 80 |
| 落後更新 | behind 時 update-branch；舊 SHA `verdict_of` 對新 SHA 為空 | 80 |

## 風險

schedule 最多延遲約 10 分鐘。GitHub 可能延後 cron。`update-branch` 遇衝突會失敗，交總調度。兩個 job 同時核對同一 SHA 靠 concurrency；rollback 以既有 revert PR 去重。

## 需 Keith 決定的項目

無。不改設定、不請 Keith 看 PR。
