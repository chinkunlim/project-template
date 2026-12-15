# PLAN-001：SPEC-004 release safety and agent efficiency

- **工作規模**：system（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-011 / SPEC-004
- **日期**：2026-12-15
- **狀態**：實作中 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-004))
    PM
      本機抓到 CI 會抓的問題
      常駐 token 減少
    架構
      寫設定檔依欄位合併
      test --changed 不綁死 graphify
    後端
      finish 乾淨 worktree
      release push
    前端
      SKILL.md 細節移 references
    UX
      成功一行 失敗給下一步
    QA
      冪等測試
      變更選測不漏測
    資安
      漏洞掃描在發版前
      tag 不刪不移
    DevOps
      CI 與本機同規則
      atomic push
    資料
      update 不刪使用者的東西
    文件
      ISSUE ADR 規格雙向連結
    維運
      舊專案平順升級
```

## 各角色的計畫

> 每個角色寫三件事：**要求**、**驗收條件**（能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：發版不再「本機全過、CI 失敗」；每次對話常駐的內容變少，品質不降。
- **驗收條件**：S1–S5；`doctor --agents` 顯示常駐字數低於實作前（實作前基準：AGENTS.md 2,827 字＋skill 描述 4,082 字）。
- **不做什麼**：不新增使用者要學的概念；新指令都能用 `agentctl help <說法>` 找到。

### 架構

- **要求**：寫設定檔一律解析後依欄位合併（R2.2）；`test --changed` 的對應方式可替換（graphify → import → 命名），核心修改一律全跑。
- **驗收條件**：S7、S8、S9、S10、S18、S19。
- **不做什麼**：不讓框架工具依賴 graphify 才能運作；不改分層規則。

### 後端

- **要求**：`finish --tag` 依序：驗收 → 乾淨 worktree 跑全部測試 → 漏洞掃描 → 升版 → 版本一致檢查 → commit → 本機 tag；`release push` 用 `git push --atomic`。
- **驗收條件**：S1、S2、S3、S5；失敗時工作區還原（沒有半套的升版）。
- **不做什麼**：不自動推送（仍需使用者同意）；不改 `commit` 的檢查內容。

### 前端

- **要求**：`frontend-design` 等長 skill 的細節移到 `references/` 後，Agent 需要時仍讀得到。
- **驗收條件**：S14；SKILL.md 的每個細節段落都有指向 `references/` 的連結。
- **不做什麼**：不刪減設計規範的內容，只搬位置。

### UX

- **要求**：成功只印一行；失敗時說明原因與下一步指令；`release push` 失敗時直接給「發 X.Y.Z+1」的指令。
- **驗收條件**：S11、S5 的失敗輸出。
- **不做什麼**：不用英文錯誤訊息（維持繁體中文）。

### QA

- **要求**：冪等測試涵蓋所有會寫檔的指令；`test --changed` 寧可多跑不可漏跑。
- **驗收條件**：S7；S10（核心修改全跑）；`finish` 永遠全跑（R3.3）。
- **不做什麼**：不讓 pre-commit 改成只跑選中的測試（見衝突 2）。

### 資安

- **要求**：發版前做漏洞掃描；已推送的 tag 不刪不移；`release push` 前照常跑推送前掃描。
- **驗收條件**：S3、S4、S5。
- **不做什麼**：沒有網路時不把漏洞掃描當作通過。

### DevOps

- **要求**：本機 `finish` 與 CI 用同一組檢查；CI 看得到 tag（atomic push）。
- **驗收條件**：S2、S5；CI workflow 不需要修改即可通過。
- **不做什麼**：不新增 CI job。

### 資料

- **要求**：`update` 移除 `compliance-scanner`、`project-auditor` 與清掉重複 hook 時，不刪使用者自己加的內容。
- **驗收條件**：S8、S13。
- **不做什麼**：不直接刪除使用者改過的 skill 檔（見衝突 3）。

### 文件

- **要求**：每個修正都有 ISSUE；新的規則寫進 `docs/standards/`；README、FEATURES、CHANGELOG 跟著更新。
- **驗收條件**：`check` 的文件聯動與 docs lint 全過；SPEC-004 改為 Implemented 時 19 個場景都有測試。
- **不做什麼**：不寫新的使用手冊，只更新既有文件。

### 維運

- **要求**：舊專案執行 `agentctl update` 後就有新功能，不需要手動步驟。
- **驗收條件**：S8、S13；用一個 v3.6.0 的範例專案跑 `update` 後 `check` 全過。
- **不做什麼**：不要求各專案重建 graphify 圖譜才能用 `test --changed`。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 建議 | 使用者的決定 |
|---|---|---|---|---|
| 1. `finish` 變慢 | QA／DevOps：每次 `finish` 都在乾淨 worktree 跑全部測試＋漏洞掃描（多約 4 分鐘與網路） | PM／UX：只做驗收時不想等那麼久 | 只有 `finish --tag`（真的要發版）才用乾淨 worktree＋漏洞掃描；不加 `--tag` 時照舊 | 照建議（2026-12-15） |
| 2. pre-commit 要不要只跑選中的測試 | DevOps：commit 時也用 `--changed`，比較快 | QA：commit 時漏跑一個測試，問題就進了歷史 | 維持現狀：pre-commit 跑既有的快速檢查；`--changed` 只給 Agent 修改時用，`finish` 全跑 | 照建議（2026-12-15） |
| 3. 移除 skill 時使用者改過的檔案 | PM：直接移除，常駐描述最少 | 資料／維運：使用者可能改過這 2 個 skill，直接刪會遺失 | 沒改過就移除；改過的先封存到 `.agents/retired/`（RULE-DATA-008）並在結果提示 | 照建議（2026-12-15） |
| 4. tag 先公開、CI 後跑 | 資安／維運：CI 失敗的 tag 不該公開（v3.7.0 就是這樣） | DevOps：CI 本身要求版本有 tag，tag 一定要跟 commit 一起推 | 維持規格：atomic push＋只往前修；本機 `finish --tag` 已補齊 CI 的檢查，CI 失敗的機率已大幅降低 | 照建議（2026-12-15） |

## 實作步驟

> 每一步走 TDD（先寫會失敗的測試），完成一個階段就 commit，並在這裡打勾。

1. [ ] 階段 1：R1.1 版本一致檢查與還原 → R1.6 寫死版號檢查 → R1.2 乾淨 worktree → R1.3 漏洞掃描 → R1.4／R1.5 `release push`（S1–S6）
2. [ ] 階段 2：R2.1 冪等測試 → R2.2 規則寫進 `data_guard.md` → R2.3 `update` 清重複（S7、S8）
3. [ ] 階段 3：R3.1 `test --changed`（graphify → import → 命名）→ R3.2 `--json` 與一行輸出 → R3.3（S9–S11、S18、S19）
4. [ ] 階段 4：R4.1 `doctor --agents` → R4.2 移除 2 個 skill 與說法對應 → R4.3 SKILL.md 60 行 → R4.4 入口檔不放會變的內容 → R4.5 常駐預算（S12–S15）
5. [ ] 全部測試、`check`、SPEC-004 改 Implemented、發 v3.8.0
