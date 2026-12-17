# keith-ops 合併閘門（試行）

`main` 就是上線。本 repo 沒有 GitHub Pages。

## 何時可以合併

必須 **三個檢查都通過，而且有實際跑過的紀錄**（`status=completed`、有 `started_at` / `completed_at`、`conclusion=success`）。`tests` 全綠但沒有獨立審查通過紀錄 → **不准合併**。

| 檢查名稱（固定） | Workflow | 作用 |
|---|---|---|
| `tests` | `.github/workflows/tests.yml` | CI：設計樣本通過／失敗路徑 + 單元測試 |
| `mechanical-check` | `.github/workflows/mechanical-check.yml` | 機械檢查：變更檔案、必要文件、設計欄位 |
| `independent-review` | `.github/workflows/independent-review.yml` | 獨立審查：結論為 **通過** 或 **要改**，與寫碼／CI 分開 |

另外：

- `merge-gate`：等上述三項完成後決定是否自動合併，失敗會留言。
- `verify-main` / `rollback`：合併入 `main` 後核對；失敗就回退。

## 獨立審查

- 檢查名稱固定為 `independent-review`。
- 由獨立 workflow 跑 `scripts/independent_review.py`，不讀 CI 結論。
- 結論寫在 check run 摘要：`獨立審查結論：通過` 或 `獨立審查結論：要改`。
- 沒有這條通過紀錄，`merge-gate` 不會開自動合併。

## 失敗自動退回（修正輪數）

CI 或審查失敗時，`merge-gate` 在 PR 留一則紀錄（含隱藏狀態）：

- 失敗項目
- 已修正輪數（每個失敗的 head SHA 計一輪）

同一 PR **失敗超過 3 輪**（第 4 個失敗 SHA）會加上 label `gate-stalled`，之後即使全綠也不再自動合併，要 Keith 處理。

Draft PR 不跑 `merge-gate`（現有 #1、#2 維持不動）。

改了閘門政策檔時也不自動合併：

- `.github/workflows/merge-gate.yml`
- `.github/workflows/independent-review.yml`
- `.github/workflows/post-merge-verify.yml`

## 自動合併

條件全過、未停線、非 draft、非政策檔變更時，執行：

```bash
gh pr merge <n> --squash --auto
```

**只開 auto-merge，不會在缺少 repo 設定時直接 merge。** 現況 `allow_auto_merge=false`、`main` 沒有分支保護，所以自動合併還不能真正生效。所需設定見文末。

## 合併後核對與回退

`post-merge-verify.yml` 在 `main` 上再跑測試與機械檢查。失敗則：

1. `git revert` 該次登陸提交（merge commit 用 `-m 1`）
2. 嘗試推回 `main`
3. 若被分支保護擋住，改推 `gate-revert-<sha>` 並開 revert PR
4. 在原 PR 留言；不刪資料

若提交已經是 `Revert`，不再回退，避免迴圈。

## 設計文件

功能／腳本／workflow 變更要有一頁設計（見 `docs/design/TEMPLATE.md`），必填：

目標、非目標、一頁介面流程、資料與元件變更、工作單元及各自完成條件、風險、需 Keith 決定的項目。

每個工作單元預計行數必須 **少於 300**。本地檢查：

```bash
python3 scripts/check_design.py docs/design/samples/complete.md    # 必須 PASS
python3 scripts/check_design.py docs/design/samples/missing-fields.md  # 必須 FAIL
```

## 需要 Keith 做的 repo 設定

此環境的 GitHub token **沒有 admin**，不能代改。合入本閘門之後請用有 admin 的帳號執行：

```bash
# 1) 允許自動合併
gh api -X PATCH repos/keithcheungmk/keith-ops -f allow_auto_merge=true

# 2) 保護 main：必填三個檢查，不要求人手 review
gh api -X PUT repos/keithcheungmk/keith-ops/branches/main/protection \
  -H "Accept: application/vnd.github+json" \
  --input - <<'EOF'
{
  "required_status_checks": {
    "strict": true,
    "checks": [
      {"context": "tests"},
      {"context": "mechanical-check"},
      {"context": "independent-review"}
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": null,
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "block_creations": false,
  "required_conversation_resolution": false
}
EOF
```

設定完成前：閘門仍會跑檢查、失敗會留言，但 `gh pr merge --auto` 會失敗並在 PR 說明缺設定。

分支保護打開後，Actions 可能無法直接推 `main` 做 revert。那時 workflow 會改開 revert PR。若要讓它直接推回，需另設「Allow specified actors to bypass」（GitHub Actions）。
