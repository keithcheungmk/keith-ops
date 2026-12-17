# 設計：keith-ops 自動合併閘門試行

在 `keith-ops` 落地「PR 不用人手審」的自動合併閘門。上線就是 `main`（本 repo 沒有 GitHub Pages）。

## 目標

PR 只有在 **CI、機械檢查、獨立審查** 全部通過、而且有實際運行證據時，才可以自動合併。CI 全綠本身不算通過。失敗要在 PR 留下簡短紀錄；同一 PR 修正超過 3 輪就停線。合併入 `main` 後自動核對，失敗就回復合併前的提交。

## 非目標

- 不合併、不改動、不關閉現有 draft PR #1、#2。
- 不刪除資料。
- 本起步 PR 本身不自動合併（閘門政策檔變更需 Keith 合併）。
- 不在沒有權限時繞過 GitHub 的 `allow_auto_merge` 或分支保護。

## 一頁介面流程

1. 作者（或 agent）開 PR，附一頁設計（本模板欄位）。
2. GitHub Actions 跑三個固定名稱檢查：`tests`、`mechanical-check`、`independent-review`。
3. `merge-gate` 等三個檢查完成，核對「有運行證據且結論為通過」。缺獨立審查紀錄 → 不准合併。
4. 任一項失敗：在 PR 留言（失敗項目、已修正輪數）。新 head SHA 失敗累計超過 3 輪 → 標 `gate-stalled`，停止自動合併。
5. 三項全過且未停線、非 draft、非閘門政策檔變更：呼叫 `gh pr merge --auto --squash`。
6. 合併進 `main` 後 `post-merge-verify` 再跑測試與機械檢查。失敗則 `git revert` 並推送，留言紀錄。

## 資料與元件變更

- 新增 workflows：`tests`、`mechanical-check`、`independent-review`、`merge-gate`、`post-merge-verify`。
- 新增腳本：`scripts/check_design.py`、`mechanical_check.py`、`independent_review.py`、`merge_gate.py`、`rollback_main.py`。
- 新增設計模板、樣本、閘門說明。
- 更新 `README.md`。
- 不改 GitHub repo 設定（此環境的 token 沒有 admin）；所需設定寫在說明裡。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| 設計檢查腳本與樣本 | 齊備樣本 PASS、缺欄位樣本 FAIL，兩個輸出可附在 PR | 160 |
| 機械檢查 | 列出變更檔；設計文件走欄位檢查；必要文件存在 | 120 |
| 獨立審查 | 固定 check 名稱 `independent-review`；結論為通過或要改；與 tests 分開 workflow | 160 |
| 合併閘門與失敗退回 | 缺證據不合併；失敗留言含輪數；>3 輪標停線；條件全過才 `--auto` 合併 | 220 |
| 合併後核對與回退 | `main` 上驗證失敗則 revert 並推送、留紀錄 | 140 |
| 說明文件 | 講清閘門、檢查名稱、停線、回退、所需 repo 設定 | 120 |

## 風險

- 沒開 `allow_auto_merge` 與分支保護時，自動合併不會真正生效；不可用立即 `gh pr merge` 繞過，否則會在未設保護時把 PR 合進去。
- 分支保護生效後，Actions 未必能直接推 `main` 做 revert；那時改開 revert PR 或允許 Actions bypass。
- 現有 #1/#2 帶另一份 `tests.yml`，本閘門合入 `main` 之後若它們 rebase，可能有檔案衝突，需另處理。本 PR 不碰那兩條分支。

## 需 Keith 決定的項目

1. 是否在本 PR 合入 `main` 之後，開啟 `allow_auto_merge`，並為 `main` 設分支保護，必填檢查：`tests`、`mechanical-check`、`independent-review`。
2. 回退推 `main` 若被保護擋住，是否允許 GitHub Actions 略過保護，或改為自動開 revert PR。
3. 閘門政策檔（`merge-gate.yml`、`independent-review.yml`、`post-merge-verify.yml`）是否維持「需 Keith 手動合併」。
