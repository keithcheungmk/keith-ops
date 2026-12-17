# 設計：獨立審查 run id 核對

試行 PR #4 已寫入 `independent-review=通過`，但閘門仍當成沒有紀錄。修正核對方式，不要改 repo 設定、不要合併本 PR、不要再 dispatch、不動 #1、#2、#4。

## 目標

讓閘門用真正的 workflow run 核對來源：即使 check 的 `html_url`／`details_url` 是 `/runs/<check run id>`，只要摘要有 `run_id:`，目前 SHA 的 dispatch「通過」要算通過。等審查時 job 不要失敗。

## 非目標

不改 repo 設定；不合併本 PR；不再 dispatch 審查；不動 #1、#2、#4；不接受 `pull_request`／`push` 自己寫的同名檢查。

## 一頁介面流程

1. 讀目前 SHA 上名稱為 `independent-review` 的 check run。
2. 取 workflow run id：先 `/actions/runs/<id>`，否則摘要 `run_id:`。不把 `/runs/<check run id>` 當 workflow run。
3. 讀該 Actions run，確認 event 是 dispatch，且檔案是 `record-independent-review.yml`。
4. 結論「通過」且 SHA 吻合才准合併；沒有紀錄只留言等待，job 結束碼 0。
5. CI／機械檢查失敗或「要改」才 job 失敗並計輪數。

## 資料與元件變更

- `scripts/review_record.py`：解析 `run_id`、組 record、等審查結束碼。
- `scripts/merge_gate.py`：用上述方法讀 workflow run；等待時不失敗。
- `tests/test_review_record.py`、`tests/test_merge_gate.py`。
- `docs/merge-gate.md` 說明 URL 與等待結束碼。
- 不改三個閘門政策 workflow 檔。

## 工作單元及各自完成條件

| 單元 | 完成條件 | 預計行數 |
|------|----------|----------|
| run id 解析 | `/runs/<check id>` 不算；摘要有 `run_id` 時 dispatch 通過算通過 | 80 |
| 等審查結束碼 | 等待時 `gate_exit_code` 為 0；真正失敗為 1 | 20 |
| 文件 | merge-gate.md 寫清核對步驟 | 40 |

## 風險

若摘要被偽造 `run_id` 指向舊的 dispatch run，仍會再查該 run 的 event／path；`pull_request`／`push` 自己的 check 沒有合法 dispatch run 就不會通過。誤把等審查當失敗會令 `record-independent-review` 重評 job 變紅。本修正把等待改為結束碼 0。

## 需 Keith 決定的項目

無。合入後由總調度再對 #4 重新評估。
