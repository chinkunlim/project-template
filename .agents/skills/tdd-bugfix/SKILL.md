---
name: tdd-bugfix
description: >-
  Enforces the Iron Law of TDD ("No production code without a failing test first",
  based on obra/superpowers test-driven-development) and offline fixture-driven bug fixing.
  Activate whenever implementing a new feature or fixing a bug.
---

# TDD & Fixture-Driven Bugfix — 測試驅動開發與防回歸修復

> **GitHub 來源基準**：整合自 [`obra/superpowers/test-driven-development`](https://github.com/obra/superpowers)。
> **可執行工具**：[`scripts/tdd_runner.py`](scripts/tdd_runner.py)

---

## 1. TDD 鐵律 (The Iron Law)

```text
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
(沒有先看到失敗的測試，就不准寫正式產品程式碼)
```

---

## 2. 自動調用 Python 工具 (`tdd_runner.py`)

Step 1 (RED)：建立預設會失敗的測試與 fixture（Python: tests/；Node: test/*.test.cjs）

```bash
python3 .agents/skills/tdd-bugfix/scripts/tdd_runner.py --new-test search_parser --fixture-ext html

```

Step 2 (Watch it Fail / Verify Green)：執行專案完整離線測試套件

```bash
python3 .agents/skills/tdd-bugfix/scripts/tdd_runner.py --verify
```

---

## 3. Red ➔ Green ➔ Refactor 標準循環

1. **RED**：執行 `tdd_runner.py --new-test <name>` 建立測試與 fixtures 靜態樣本，填入預期斷言並執行 `--verify` **親眼確認它失敗**。
2. **GREEN**：在 `src/` 撰寫通過測試所需的**最小原子化實作**，再次執行 `--verify` 確認全套測試 100% 綠燈。
3. **REFACTOR**：在保持全綠的前提下，使用 `code-review-guard` 檢查並消除重複程式碼（DRY）與過長函式（Atomic）。

## 相關規範（需要時才讀）

- 決定走 TDD 或先寫規格時：[`docs/standards/testing/sdd_bdd_tdd.md`](../../../docs/standards/testing/sdd_bdd_tdd.md)
- 寫測試、準備測試樣本時：[`docs/standards/testing/virtual_testing.md`](../../../docs/standards/testing/virtual_testing.md)
- 回報完成或 commit 前：[`docs/standards/testing/empirical_evidence.md`](../../../docs/standards/testing/empirical_evidence.md)
- 修改或寫入資料、文件正文時：[`docs/standards/coding/data_guard.md`](../../../docs/standards/coding/data_guard.md)
- 規劃資料路徑與產出目錄時：[`docs/standards/env/data_dir_layout.md`](../../../docs/standards/env/data_dir_layout.md)
- 安裝或升級套件、執行工具時：[`docs/standards/ENVIRONMENT_AND_DEPENDENCIES.md`](../../../docs/standards/ENVIRONMENT_AND_DEPENDENCIES.md)
- 需要負載、資安掃描、無障礙或視覺回歸測試時：[`docs/standards/testing/optional_tests.md`](../../../docs/standards/testing/optional_tests.md)
