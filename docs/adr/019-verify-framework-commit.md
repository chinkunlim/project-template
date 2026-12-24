# ADR-019：external 模式取得框架後核對 commit，不只看 tag

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 深度檢查

## 1. 背景與問題

external 模式（SPEC-009）在新電腦上用 `git clone --branch v<版本>` 取框架，只核對檔案裡的版本號。git tag 可以被移動；母版的 GitHub 帳號或 repo 一旦被入侵，改過的框架會在每台新電腦、每個專案第一次執行時被取用，而框架程式會以使用者權限執行。`.agents/framework.lock` 已記錄 `template_commit`，但只有 7 碼短 hash，取得時也沒有比對。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持只看 tag | 簡單 | 移動 tag 就能換掉框架 |
| B. lock 記完整 40 碼 commit；clone 後比對 `git rev-parse HEAD`，不符就不使用 | 改動小；換掉 tag 會被發現 | 母版要是被入侵後才發新版，B 擋不住（那是發版流程的問題） |
| C. B＋發版時簽 tag（`git tag -s`）並驗簽 | 更完整 | 要管理簽章金鑰 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 決定），C 之後再評估。

## 4. 影響與代價

- `framework_install.write_lock` 改寫完整 hash；`scripts/agentctl.py` 的 `fetch()` 比對；舊的短 hash 照舊接受（比對前綴）並提示下次更新會補完整 hash。
- 測試：假 repo 移動 tag 後取用失敗。

## 5. 實作（2026-12-24）

- `framework_install.write_lock` 多記 `framework_commit`：tag `v<版本>` 指向的完整 40 碼 commit（`tag_commit()`；tag 還不存在時留空）。
- `scripts/agentctl.py` 的 `fetch()` clone 後比對 `git rev-parse HEAD`；不符時以 exit 3 拒絕並說明「tag 可能被移動過」，快取不會留下半個資料夾。
- 舊的 lock 沒有 `framework_commit`：照常取得並記下這次的 commit（trust on first use），之後每次都比對。
- `framework mode external`（使用者同意的切換）一律先清掉舊的 `framework_commit`，第一次真正取得時記錄當時的 commit；之後手動改 `project.toml` 的 source 或 tag 被移動，都會被比對擋下。
