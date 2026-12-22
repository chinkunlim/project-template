# SPEC-012：修正要有 ISSUE、決策要有 ADR，commit 時就擋下（可寫原因放行）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-021；延續 [SPEC-007](007-rules-by-tools-and-noun-verb-cli.md) R1.3（只提醒）、[SPEC-011](011-collaboration-and-records.md)
- **工作規模**：module（理由：改 `commit` 與 `finish` 的檢查；不改分層、安裝與發版步驟；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

Agent 修正問題時常直接改程式、不寫紀錄。2026-12-22 盤點：v3.6.0 之後 13 個 `fix` commit 有 3 個沒有 ISSUE；更多修正混在 `feat` commit 裡（SPEC-011 的 commit 至少 3 個真的 bug 沒寫 ISSUE）。原因是 `commit` 對 `fix` 只印一行提醒，而且只看類型是 `fix`；新增依賴、改分層也沒有任何工具要求 ADR。

使用者決定（2026-12-22）：擋下，但可以寫明原因放行。

## 2. 使用情境

- Agent 用 `fix(...)` commit、訊息與這次的變更都沒有 ISSUE：被擋下，提示 `agentctl issue new …` 或 `--no-issue "原因"`。
- Agent 用 `feat(...)` commit，但改了程式也改了既有的測試檔：同樣要 ISSUE 或原因。
- Agent 升級一個依賴修漏洞：要 ADR 或 `--no-adr "安全性小版本升級"`。
- 發版前：上次發版以來沒有紀錄、也沒寫原因的 commit 讓 `release preflight`／`finish --tag` 不通過；事後補寫的 ISSUE／ADR 在內文寫上那個 commit 的短 SHA 就算補記。

## 3. 需求

- **R1**：修正類的 commit 必須連到 ISSUE：訊息（標題、內文、`--refs`）有 `ISSUE-NNN`，或這次的變更新增／修改了 `docs/known-issues/NNN-*.md`。否則擋下，除非加 `--no-issue "原因"`（原因寫進 `No-Issue:` trailer）。
- **R2**：「修正類」是：類型為 `fix`；或類型為 `feat`／`refactor`／`perf`／`chore`，且（訊息有修正、bug、錯誤、fix、bugfix、regression 等字，或同時改了程式與**既有的**測試檔）。`test`／`docs`／`wip`／交接類 commit 不算。
- **R3**：決策類的變更必須連到 ADR：依賴檔（`pyproject.toml`、`package.json`）的依賴有增減或改版，或 `.agents/project.toml` 的 `layers`／`env_access_layers` 改變。訊息有 `ADR-NNN` 或這次新增／修改了 `docs/adr/NNN-*.md`，否則擋下，除非 `--no-adr "原因"`（寫進 `No-Adr:`）。
- **R4**：擋下時一次列出缺什麼、為什麼判斷是修正／決策、兩個做法（補紀錄、寫原因）；不修改任何檔案。
- **R5**：`release preflight` 與 `finish --tag` 列出上次 tag 以來仍缺紀錄的 commit（同 R1–R3 的判斷，套在每個 commit 上）；某份 ISSUE／ADR 內文提到那個 commit 的短 SHA 也算已記錄。有缺就不通過。
- **R6**：判斷邏輯只有一份（`.agents/lib/record_gate.py`），`commit` 與 `finish` 共用；原本的一行提醒（SPEC-007 R1.3）由本規格取代。
- **R7**：補記：v3.6.0 之後沒有 ISSUE 的 3 個 `fix` commit，與 SPEC-011 裡 3 個沒寫 ISSUE 的 bug，各寫 ISSUE。

### 不做 (Out of scope)

- 不改寫已經存在的 commit（補記用「ISSUE 內文寫 commit SHA」）。
- 不判斷修正是否「值得」寫 ISSUE：小修正由 Agent 寫原因放行，原因留在 git 紀錄裡可查。

## 4. 介面 / API

- `agentctl commit … [--no-issue "原因"] [--no-adr "原因"]`
- `record_gate.commit_problems(message, commit_type, changes, diff) -> list[str]`；`record_gate.unrecorded_since_tag(root) -> list[str]`

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（fix 沒有 ISSUE）**：Given 新專案改了程式 When `commit -m "fix(services): …"` Then 擋下並提示兩個做法，沒有 commit。
- **S2（有 ISSUE 就通過）**：Given 同上 When 訊息加 `ISSUE-001`，或同一個 commit 新增了 ISSUE 檔 Then 通過。
- **S3（寫原因放行）**：Given 同上 When `--no-issue "錯字"` Then 通過，commit 有 `No-Issue: 錯字`。
- **S4（混在 feat 裡的修正）**：Given 改了程式也改了既有的測試檔 When `commit -m "feat(services): …"` Then 擋下；只新增測試檔的 `feat` 通過。
- **S5（依賴變更要 ADR）**：Given `pyproject.toml` 加了一個依賴 When `commit` Then 擋下；`--no-adr "原因"` 或訊息有 `ADR-NNN` 通過。
- **S6（發版前總檢查）**：Given 上次 tag 之後有一個缺紀錄的 fix commit When `finish` 的發版檢查 Then 列出它並不通過；一份 ISSUE 內文寫上它的短 SHA 後通過。
- **S7（補記）**：Given 母版 When 發版前總檢查 Then 沒有缺紀錄的 commit；補記的 ISSUE 都存在且列在索引。

## 6. 未決問題

- 無。

## 相關文件

- [ISSUE-036](../known-issues/036-autosave-waits-on-open-stdin.md)
