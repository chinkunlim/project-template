# ADR-024：審查角色：開工用全部角色，之後依情況建議

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：`TASK-035`（SPEC-023）

## 1. 背景與問題

2026-12 的四次深度檢查都靠「從很多專業角度看」才找到問題（第三輪 17 個角度、第四輪 25 個），但這些角度只存在對話裡：

- 新專案開工時，計畫只寫 3 個（module）或 11 個（system）角色（ADR-006），隱私、威脅建模、AI 上下文成本、授權等角度沒人看。
- 後續開發每次都要靠人記得「這次該從哪些角度看」；角色清單寫死，改到 MCP 工具的小功能和改說明文件用的是同一組角色。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 角色目錄＋開工全角色計畫（新舊專案都強制）＋之後依改動建議角色，ADR-006 的固定角色當底線 | 開工不漏角度；之後只看相關角度，token 與時間成本可控；ADR-006 不用推翻 | 既有專案更新後要補一份啟動計畫才會通過 check |
| B. 取消固定角色，完全依建議 | 最彈性 | 建議規則漏判時，連 PM／QA／資安都可能沒看；要推翻 ADR-006 |
| C. 只提供 `plan --kickoff`，不強制 | 不影響既有專案 | 和現在一樣靠人記得，四次檢查的經驗留不下來 |

## 3. 決策與理由

選 **A**（使用者 2026-12-25 決定：「保留當底線，再加建議」、「新專案＋既有專案都強制」）。

1. **角色目錄** `.agents/lib/review_roles.py`：25 個角色，每個有名稱、要看什麼（問題清單）、觸發條件（路徑樣式、關鍵字）、相關規範。ADR-006 的 11 個角色併入目錄：後端併入「軟體架構與後端」、UX 併入「前端、UX 與無障礙」、DevOps 併入「發版與 DevOps」、資料併入「資料與升級遷移」、維運併入「可觀測性與維運」。
2. **開工**：`agentctl plan "<標題>" --kickoff` 產生寫滿 25 個角色的啟動計畫（每個角色：現況診斷、要求、驗收條件、不做什麼）。`init_project` 建立新專案時自動產生草稿。
3. **強制**：`check` 新增 `kickoff` 項：`docs/plans/` 沒有啟動計畫就不通過。update_all 把它當成專案自己的項目（和 lint 一樣），更新照樣提交，但專案的 check 會一直提醒到補上為止。
4. **之後**：`agentctl roles suggest` 依改到的檔案、任務卡 paths、標題與描述建議角色並說明理由；`plan --scope module|system` 用「ADR-006 底線＋建議角色」，`--roles` 可再加；`feature` 不寫計畫，但會列出建議看的角色。

## 4. 影響與代價

- 既有專案更新到這版後，`check` 會因缺啟動計畫不通過，要在各專案的對話裡執行 `agentctl plan "<專案名> 啟動計畫" --kickoff` 並填寫。
- 建議規則是關鍵字與路徑比對，會漏判；所以底線角色不拿掉，使用者也可以用 `--roles` 補。
- 要同步修改：`multi-role-plan` skill、`docs/standards/testing/sdd_bdd_tdd.md` §2、RULE-CORE-016、help 說法表、ADR-006（加註「角色清單由 ADR-024 的目錄延伸」）。

## 相關文件

- [ISSUE-072](../known-issues/072-spec-done-marks-mentioning-plans.md)
- [ISSUE-077](../known-issues/077-release-lessons-v326.md)
- [ISSUE-078](../known-issues/078-multi-role-review-gaps.md)
