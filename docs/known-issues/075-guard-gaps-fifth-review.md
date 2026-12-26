# ISSUE-075：Guard gaps found in the fifth review

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

GIT_CONFIG_KEY_0=core.hooksPath env turned hooks off; gh api --method=POST, -XPOST and -fname=x, wget --body-file, security find-generic-password -w, rm -rf $DATA_DIR, ../ paths in Edit, hook scripts, CI workflows and .mcp.json, public gh writes and git reset --hard went through without asking

- **錯誤訊息**：guard 判定為 pass（第五次檢查的 72 條探測指令，`/private/tmp/.../probe.py`）
- **重現步驟**：把 BLOCK／ASK 清單的指令交給 `bash_guard.judge()`，或用 `agentctl guard edit` 送 `../` 路徑
- **影響範圍**：母版與所有子專案的 Claude Code 守門 hook

## 2. 根本原因

The guard only read git -c and git config, matched gh api options only in their separate form, compared paths as written, and listed only the hooks folder and the guard itself as protected
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

Block git config set through the environment; parse attached gh api options; normalise paths; protect what hooks run, .github/workflows and .mcp.json; ask before public GitHub writes, Keychain reads, deleting variable folders and commands that throw away local work (user decisions S7, S8, S9)（相關程式碼註解加 `Refs: ISSUE-075`）

## 4. 防回歸

tests/test_issue075.py::GuardGapTest::test_bash_decisions

## 相關文件

- [SPEC-021](../specs/021-bash-guard-hook.md)
