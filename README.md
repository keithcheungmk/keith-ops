# keith-ops

Operations and infrastructure automation repository.

`main` 就是上線（沒有 GitHub Pages）。PR 合併閘門見 **[docs/merge-gate.md](docs/merge-gate.md)**。

## 閘門摘要

PR 要自動合併，必須：

- `tests` 實際跑過而且通過
- `mechanical-check` 實際跑過而且通過
- 目前 head SHA 上有外部寫入的 `independent-review`（結論「通過」）。寫碼助手不能自己寫通過。舊 SHA 的通過不算。

只有 CI 綠燈不算通過。失敗會在 PR 留言並計修正輪數；超過 3 輪標 `gate-stalled`。政策檔變更不自動合併，交總調度核對，不請 Keith 看 PR。`GITHUB_TOKEN` 自動合併後以 `verify-main` 的 schedule 核對 `main`（不依賴該次 push）。落後 main 的 PR 由閘門或 `post-merge-verify` 的 `wake-behind`（schedule）更新分支，再對新 head `workflow_dispatch` `tests`／`mechanical-check`；更新後舊 SHA 審查不算。

設計一頁模板：`docs/design/TEMPLATE.md`。
