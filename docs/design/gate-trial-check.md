# 閘門試行：齊備設計樣本

這份文件用來驗證 `keith-ops` 合併閘門：`tests` 與 `mechanical-check` 應通過，`independent-review` 保持沒有紀錄，閘門只留言等待、不得合併。

## 目標

新增一份欄位齊備的一頁設計，讓機械檢查能通過。本 PR 只驗證閘門在「CI 綠、尚未獨立審查」時會等待而不自動合併。

## 非目標

不改閘門政策檔與腳本；不寫入 `independent-review`；不合併本 PR；不改 repo 設定；不動 draft PR #1、#2。

## 一頁介面流程

1. 從最新 `main` 開非 draft PR，只加本設計與一份說明。
2. `tests` 與 `mechanical-check` 跑完。
3. `merge-gate` 發現目前 head SHA 沒有獨立審查紀錄，留言等待，不開啟自動合併。
4. 總調度核對留言與檢查結果；本試行到此結束。

## 資料與元件變更

- 新增 `docs/design/gate-trial-check.md`（本檔）
- 新增 `docs/gate-trial-note.md`（試行說明，不改閘門行為）

不改 workflow、腳本、權限或外部系統。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| 齊備一頁設計 | 七個必填欄位都有實質內容，`check_design.py` 結束碼 0 | 80 |
| 試行說明 | `docs/gate-trial-note.md` 寫明本 PR 只驗證閘門、不寫審查、不合併 | 40 |

## 風險

本 PR 內容只是文件，失敗不會刪資料。若有人誤寫入獨立審查「通過」，閘門可能自動合併；本試行刻意不寫入審查。

## 需 Keith 決定的項目

無。repo 設定已由總調度處理；本試行不改設定、不請 Keith 看 PR。
