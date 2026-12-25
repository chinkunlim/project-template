# ADR-013：框架更新會移除退役檔、把舊格式 AGENTS.md 換成新格式

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-023`

## 1. 背景與問題

框架更新原本有兩條原則：「母版已移除的檔案只列出、不刪」與「專案的 `AGENTS.md` 永遠不碰」。v3.13 把三份大規範檔拆進模組後刪除、`AGENTS.md` 改成 4000 字以內的新格式，新版的 `docs lint` 會檢查這兩件事，於是每個 v3.6 專案更新後 `check` 都不通過、不能 commit（ROADMAP R-12；[SPEC-013](../specs/013-upgrade-old-projects.md) §1）。每個專案都要人工刪檔、重寫 `AGENTS.md`，違反「一鍵平滑更新」（RULE-CORE-014）。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持原則，只在訊息提醒 | 更新器絕不刪改專案檔 | 每個舊專案都卡在 `check`，要人工處理；同樣的事做 N 次 |
| B. 讓 `docs lint` 放過退役檔與舊格式 | 不動專案檔 | 舊規範和新規範並存、內容矛盾；放寬檢查等於讓問題永遠留著 |
| C. 更新器處理：沒改過的退役檔刪除、改過的封存；舊格式 `AGENTS.md` 封存後用新格式重寫 | 一次更新就到位；專案的修改都留在 `.agents/retired/` 與 git 歷史 | 更新器開始刪檔、改專案擁有的 `AGENTS.md`；舊 `AGENTS.md` 裡的專案專屬內容要人搬到 `PROJECT_RULES.md` |

## 3. 決策與理由

選 C（ROADMAP R-12 的要求，2026-12-22 對話整理）。刪除只限「lock 有記錄、內容和安裝時相同」的框架檔，git 歷史保留原檔；內容不同就搬到 `.agents/retired/<原路徑>`，和 skill 退役（SPEC-004 R4.2）、RULE-DATA-008 一致。`AGENTS.md` 只在規則區段沒有任何 `RULE-CORE-NNN`（v3.6 以前的格式）時重寫，舊檔封存為 `.agents/retired/AGENTS.v<舊版本>.md`，訊息列出舊檔多出的章節；已是新格式的 `AGENTS.md` 仍然不碰。B 不採用：放寬檢查會讓兩套規範長期並存。

## 4. 影響與代價

- `update_framework.py` 新增 `retire_files`、`migrate_agents_md`；更新器說明與 `update_all.py` 的「不刪檔」說明一起改。
- 產生 `AGENTS.md` 的範本從 `src/project_template/packs/project_docs.py` 移到框架函式庫 `.agents/lib/agents_md.py`（更新器不能依賴 `src/`），新專案與更新共用一份。
- 之後母版再刪框架檔，不必寫遷移程式：更新器會處理。要刪的若是專案常改的檔案，先想清楚封存後專案怎麼接手。

## 相關文件

- [SPEC-013](../specs/013-upgrade-old-projects.md)
- [ADR-012](012-evaluate-copier-for-template-updates.md)
- [SPEC-019](../specs/019-prompt-injection-defenses.md)
- [ISSUE-053](../known-issues/053-new-core-rules-never-reach-projects.md)
- [ISSUE-071](../known-issues/071-template-only-commands-shipped.md)
