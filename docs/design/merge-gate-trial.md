# 設計：keith-ops 自動合併閘門試行

在 `keith-ops` 落地「PR 不用人手審」的自動合併閘門。上線就是 `main`（本 repo 沒有 GitHub Pages）。

## 目標

PR 只有在 **CI、機械檢查** 通過（有運行證據），而且 **目前 head SHA** 有與寫碼分開的獨立審查「通過」紀錄時，才可以自動合併。寫碼助手不能自己寫通過。失敗要在 PR 留下簡短紀錄；同一 PR 修正超過 3 輪就停線。合併入 `main` 後自動核對；直接推回成功才算回退完成。

## 非目標

- 不合併、不改動、不關閉現有 draft PR #1、#2。
- 不刪除資料。
- 不改 `allow_auto_merge` 或 `main` 分支保護（交總調度）。
- 不用腳本規則冒充獨立審查。
- 不請 Keith 看 PR。

## 一頁介面流程

1. 作者（或寫碼 agent）開 PR，附一頁設計。
2. Actions 跑 `tests`、`mechanical-check`（含原「假獨立審查」的機械規則）。
3. 總調度對 **目前 head SHA** dispatch `independent-review`，結論只能是通過或要改。
4. `merge-gate` 核對 CI 證據，並只接受 dispatch 寫在這個 SHA 上的審查紀錄。缺紀錄或舊 SHA → 不准合併。
5. 失敗：留言（失敗項目、已修正輪數）。超過 3 輪 → `gate-stalled`，交總調度。
6. 全過且非政策檔、非 draft：`gh pr merge --auto --squash`。
7. 合入 `main` 後核對；失敗則 revert 並嘗試推 `main`。推唔出就開 revert PR，標明自動回退未完成。

## 資料與元件變更

- Workflows：`tests`、`mechanical-check`、`merge-gate`、`post-merge-verify`、`record-independent-review`。
- 刪除會自動判通過的 `independent-review.yml` 與 `scripts/independent_review.py`。
- 腳本：`check_design.py`、`mechanical_check.py`、`review_record.py`、`record_independent_review.py`、`merge_gate.py`、`rollback_main.py`。
- 更新 README 與 `docs/merge-gate.md`。
- 不改 GitHub repo 設定。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| 設計檢查腳本與樣本 | 齊備樣本 PASS、缺欄位樣本 FAIL | 160 |
| 機械檢查 | 變更檔、設計欄位、必要文件、workflow 名稱、私鑰；含原獨立審查機械規則 | 250 |
| 獨立審查紀錄 | 只由 dispatch 寫入目前 SHA；pull_request 自我檢查不算；舊 SHA 不算 | 220 |
| 合併閘門 | 缺本 SHA 通過紀錄不合併；失敗留言；政策檔交總調度 | 280 |
| 合併後核對與回退 | 推 main 成功才算完成；開 revert PR 不算完成 | 160 |
| 說明文件 | 講清產生方式、SHA 核對、停線、回退限制 | 140 |

## 風險

- `record-independent-review.yml` 未合入 `main` 前，dispatch 不會跑，獨立審查會一直缺紀錄——這是預期，不是改用腳本通過。
- 沒開 `allow_auto_merge` 與分支保護時，自動合併不會真正生效；不可用立即 `gh pr merge` 繞過。
- 保護 `main` 後 Actions 不能直接推 revert，自動回退完成不了，除非總調度之後設 bypass 或對 revert PR 寫審查。
- #1/#2 帶另一份 `tests.yml`，本閘門合入後若 rebase 可能衝突。本 PR 不碰那兩條分支。

## 需 Keith 決定的項目

無（repo 設定與獨立審查寫入交總調度；不請 Keith 看 PR）。
