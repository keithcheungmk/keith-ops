# keith-ops 合併閘門（試行）

`main` 就是上線。本 repo 沒有 GitHub Pages。

## 何時可以合併

必須 **CI、機械檢查都實際跑過而且通過**，並且 **目前 head SHA** 上有獨立審查「通過」紀錄。CI 全綠本身不算通過。寫碼流程產出的 `independent-review` check **不算**。

| 名稱 | Workflow | 作用 |
|---|---|---|
| `tests` | `.github/workflows/tests.yml` | CI：設計樣本通過／失敗路徑 + 單元測試 |
| `mechanical-check` | `.github/workflows/mechanical-check.yml` | 機械檢查：變更檔、必要文件、設計欄位、workflow 名稱、私鑰 |
| `independent-review` | 見下一節 | 與寫碼分開的審查結論：通過／要改 |

另外：`merge-gate` 決定是否 `--auto` 合併；`verify-main` / `rollback` 在合入 `main` 後核對。

## 獨立審查怎樣產生、怎樣核對 SHA

**紀錄方式：** 由 `record-independent-review.yml` 用 Checks API 把 check run **名稱固定為 `independent-review`** 寫到指定 SHA，結論只能是「通過」或「要改」。順便寫同名 commit status。

**誰可以寫入：** 只接受 `repository_dispatch`（event type `independent-review`）或 `workflow_dispatch`。`GITHUB_TOKEN` 不能觸發 dispatch，所以寫碼 PR 上的 Actions **不能自己給自己寫通過**。

**閘門怎樣核對：**

1. 只查 **目前 PR head SHA** 上名稱為 `independent-review` 的 check run。舊 SHA 的通過不會出現在這個清單，也不算。
2. 取出 **workflow run id**：優先用 URL 裡的 `/actions/runs/<id>`；若 `html_url`／`details_url` 是 `/runs/<check run id>`（這不是 workflow run），改用摘要裡的 `run_id:`。用這個 id 讀 Actions run，確認 `event` 是 `repository_dispatch` 或 `workflow_dispatch`，且 workflow 檔是 `record-independent-review.yml`。
3. summary／title／external_id 必須含這個 SHA，結論與「通過／要改」一致。
4. `pull_request` / `push` 來源即使名稱相同、conclusion=success，也會被丟掉。

總調度寫入（workflow 合入 `main` 之後才聽得到 dispatch）：

```bash
gh api repos/keithcheungmk/keith-ops/dispatches \
  -f event_type=independent-review \
  -F client_payload[sha]='<目前 head SHA>' \
  -F client_payload[verdict]='通過'
```

`verdict` 只能是 `通過` 或 `要改`。

寫入後，同一個 `record-independent-review` job 會對該 SHA 所屬的 **open PR** 再跑 `merge_gate.py`（不依賴 `pull_request` synchronize）。若 CI、機械檢查和該 SHA 的「通過」都齊，而且不是 draft、不是政策檔、沒有 `gate-stalled`，就 `gh pr merge --squash --auto`。

`record-independent-review.yml` 已在 `main`。沒有目前 head SHA 的通過紀錄就不合併。不要用腳本自動判通過來代替。

## 失敗自動退回（修正輪數）

CI／機械檢查失敗，或獨立審查結論為 **要改** 時，計一輪（每個失敗的 head SHA 一輪）。超過 3 輪加上 `gate-stalled`。交總調度核對，不請 Keith 看 PR。

**等審查（尚未有獨立審查紀錄）不算修正輪數**，不會因此停線。仍會留言「等待獨立審查」，且不准合併。重新評估時，只等待審查則 `merge-gate` job 結束碼 0；CI／機械檢查失敗或審查「要改」才令 job 失敗。

Draft PR 不跑 `merge-gate`（#1、#2 維持不動）。

改了閘門政策檔時也不自動合併：

- `.github/workflows/merge-gate.yml`
- `.github/workflows/record-independent-review.yml`
- `.github/workflows/post-merge-verify.yml`

留言交總調度核對，不請 Keith 看 PR。

## 自動合併

條件全過、未停線、非 draft、非政策檔變更時：

```bash
gh pr merge <n> --squash --auto
```

只用 `--auto`，不會在缺少 repo 設定時直接 merge。`allow_auto_merge` 與 `main` 分支保護 **本次不改**，交總調度之後處理。

### 落後 main（strict / BEHIND）

`main` 保護是 strict：PR 落後 `main` 時，即使審查通過並已開 auto-merge，也會停在 **BEHIND**，不會合。閘門會用 `update-branch` 自動把同 repo 的非 draft PR 更新到最新 `main`（不請 Keith）。

`GITHUB_TOKEN` 的 `update-branch` **不會**正常跑後續 `pull_request` workflow（就算有 synchronize 也可能停在等待批准）。因此更新後會對 **PR 分支** 發 `workflow_dispatch` 給 `tests.yml` 和 `mechanical-check.yml`。檢查名稱仍是 `tests`、`mechanical-check`，記在**新** head SHA。`workflow_dispatch` 即使由 `GITHUB_TOKEN` 發出也會執行，不需人批准 workflow。`mechanical-check` 在 dispatch 沒有 `pull_request.base.sha` 時，用輸入的 `base_sha` 或 `merge-base` 對 `main`，不用整個工作區代替 PR diff。

**更新後 head SHA 改變，舊 SHA 的 `independent-review` 通過不算。** 必須對**新** head 再寫入通過。做不到自動沿用舊審查——這是故意的。若 `update-branch` 失敗（衝突等），留言交總調度，不請 Keith 看 PR。

**main 前進之後，已開的 PR 不會收到 `pull_request` 事件。** 若 auto-merge 已開、PR 停在 BEHIND，閘門不會自己再跑。因此 `post-merge-verify` 的 **schedule／workflow_dispatch** 在核對 `main` 成功之後，由 **`wake-behind`** job 找出同 repo、非 draft、open、`mergeable_state=behind` 的 PR，更新分支、等新 head、再 dispatch `tests`／`mechanical-check`。`verify-main` 維持 `contents: read`；寫入權限只給 `wake-behind`。更新或 dispatch 失敗留言交總調度，不請 Keith。

Draft #1、#2 不跑閘門，schedule 也不更新 draft。

`record-independent-review.yml` 寫入結論後會再跑 `merge_gate.py`，該 job 的 `actions` 為 **write**，才可以在這條路徑 `update-branch` 後 dispatch。這是政策檔，不自動合併。

## 合併後核對與回退

`GITHUB_TOKEN` 造成的合併 **不會** 再觸發 `push` workflow，所以 `tests.yml` / `mechanical-check.yml` / `post-merge-verify.yml` 的 **push** 執行不會出現。人手 `gh` 合併仍會有 push。

合併後核對改由 `post-merge-verify.yml` 的 **`schedule`（每 10 分鐘）** 與 **`workflow_dispatch`** 核對 `main` 最新提交（檢查名稱仍是 `verify-main`；失敗才跑 `rollback`）。人手合併的 `push` 仍會跑同一份 workflow。

若該 SHA 已有成功的 `verify-main`，或回退已真正落到 `main`（`rollback` check **success**），或已是 revert 提交，或已有**尚未關閉**的 `gate-revert-*` PR，就 **不要重複核對或重複回退**。`rollback` 以 failure 結束且沒有可用 revert PR 時，下一次核對仍要再試，並留言交總調度。開 revert PR **仍不算**自動回退完成。

失敗則：

1. `git revert` 該次登陸提交（merge commit 用 `-m 1`）
2. 嘗試推回 `main` — **只有這步成功才算自動回退完成**
3. 若被分支保護擋住，開 `gate-revert-<sha>` PR，並在原 PR 註明 **自動回退未完成**
4. 不刪資料

開 revert PR **不算**自動回退完成。保護 `main` 之後，不改 repo 設定就不能直接推 `main`，因此 **不能在無人介入下完成回退**。不需 Keith 審 PR 的做法：revert PR 走同一閘門，由總調度對 **revert 的 head SHA** 寫入 `independent-review=通過`，再 `--auto` 合併。若要完全自動推回 `main`，需要之後設 Actions bypass（本次不改設定）。

## 設計文件

功能／腳本／workflow 變更要有一頁設計（`docs/design/TEMPLATE.md`），必填：

目標、非目標、一頁介面流程、資料與元件變更、工作單元及各自完成條件、風險、需 Keith 決定的項目。

每個工作單元預計行數必須 **少於 300**。

```bash
python3 scripts/check_design.py docs/design/samples/complete.md    # 必須 PASS
python3 scripts/check_design.py docs/design/samples/missing-fields.md  # 必須 FAIL
```
