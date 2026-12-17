# 設計：自動合併後核對與落後分支

`GITHUB_TOKEN` 自動 squash 合併不會觸發 `push` workflow，合併後核對與回退不會跑。另：strict 保護下落後 PR 會停在 BEHIND；`update-branch` 也不會讓新 head 的必要檢查自己跑完。

## 目標

自動合併入 `main` 之後，仍要核對最新提交（`verify-main`）；已核對過就不要重複回退。核對失敗仍嘗試回復；開 revert PR 不算回退完成。落後的非 draft PR 自動更新分支後，要在新 head 上真正跑起 `tests` 和 `mechanical-check`；舊 SHA 審查不算。

## 非目標

不改 repo 設定；不合併本 PR；不動 draft #1、#2；不沿用舊 SHA 的獨立審查；不把 revert PR 當成回退完成；不加需要人批准 workflow 的步驟。

## 一頁介面流程

1. 閘門若 `mergeable_state=behind`，先 `update-branch`，等新 head SHA，再對該 PR 分支 `workflow_dispatch` `tests.yml` 與 `mechanical-check.yml`（名稱仍是 `tests`／`mechanical-check`，記在新 SHA）。留言說明舊審查不算。
2. `GITHUB_TOKEN` 合併後沒有 push。`post-merge-verify` 以 schedule／workflow_dispatch 核對 `main` 最新 SHA。
3. 核對成功（或已成功核對而 skip）後，`wake-behind` job 找出同 repo、非 draft、open、`behind` 的 PR，更新分支並 dispatch 必要檢查。Draft #1、#2 不更新。舊 SHA 審查不算。
4. 該 SHA 已有成功 `verify-main`，或 rollback 已成功落到 main，或已有尚未關閉的 `gate-revert-*` PR，則 skip 核對。rollback failure 且沒有可用 revert PR → 再試並交總調度。
5. 核對失敗則 revert 並嘗試推 `main`；推唔出就開 revert PR 並標明未完成。`git revert` 失敗則留言交總調度，下次再試。

## 資料與元件變更

- `.github/workflows/record-independent-review.yml`：`actions: write`（寫入審查後跑 merge_gate 時可 dispatch）。
- `.github/workflows/post-merge-verify.yml`：`wake-behind` job（contents／pull-requests／actions write）；`verify-main` 維持 contents: read。
- `scripts/wake_behind.py`、`pr_behind.py`、`verify_skip.py`。
- `docs/merge-gate.md`。不改 repo 設定。政策檔仍交總調度，不自動合併，不請 Keith 看 PR。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| 核對 skip | 成功 verify、rollback success、或 open gate-revert PR 才 skip；failure 且無 PR 則再試 | 140 |
| schedule 核對 | 不依賴該次 push；檢查名稱 `verify-main`／`rollback` | 80 |
| 落後更新＋dispatch | behind 時 update-branch；對新 head dispatch tests／mechanical-check；舊 SHA 審查為空 | 160 |
| schedule 叫醒 | 核對 main 後更新同 repo 非 draft behind PR；跳過 draft；失敗留言交總調度 | 80 |
| record 權限 | record-independent-review 的 actions 為 write | 40 |
| dispatch 基準 | 無 `pull_request.base.sha` 時用 `base_sha` 或 merge-base，不用整棵樹當 diff | 80 |

## 風險

schedule 最多延遲約 10 分鐘。GitHub 可能延後 cron。`update-branch` 遇衝突會失敗，交總調度。synchronize 若停在等待批准，閘門改認已完成的 dispatch check。無法令 `GITHUB_TOKEN` 的 pull_request 事件自己跑完必要檢查——改靠 dispatch。

## 需 Keith 決定的項目

無。不改設定、不請 Keith 看 PR。
