# 自動合併後核對試行

這份說明不改閘門行為、不改 workflow、不改腳本、不改政策檔。

本 PR 只用來證明：閘門自動 squash 合併入 `main` 之後，即使 GitHub 不為 `GITHUB_TOKEN` 再觸發 `push` workflow，`post-merge-verify` 仍會用 **schedule**（或 `workflow_dispatch`）核對最新 `main`（檢查名稱 `verify-main`）。已核對過就不要重複。

不做：寫入 `independent-review`、合併本 PR、改 repo 設定、動 draft PR #1 與 #2。
