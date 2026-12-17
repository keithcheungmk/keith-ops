# keith-ops

Operations and infrastructure automation repository.

`main` 就是上線（沒有 GitHub Pages）。PR 合併閘門見 **[docs/merge-gate.md](docs/merge-gate.md)**。

## 閘門摘要

PR 要自動合併，必須三個固定名稱檢查都 **實際跑過而且通過**：

- `tests` — CI
- `mechanical-check` — 變更檔與必要文件
- `independent-review` — 獨立審查結論（通過／要改）

只有 CI 綠燈不算通過。失敗會在 PR 留言並計修正輪數；超過 3 輪標 `gate-stalled`，停止自動合併。合併入 `main` 後會再核對，失敗就 revert。

設計一頁模板：`docs/design/TEMPLATE.md`。
