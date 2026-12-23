# ISSUE-049：只改文件的 commit 之後，status 一直誤報 graphify 圖譜過期

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

母版 d6fe26c（只改 ROADMAP）之後，執行 graphify update . 仍顯示「graphify 圖譜比最新的 commit 舊」

- **錯誤訊息**：`⚠️ graphify 圖譜比最新的 commit 舊：先執行 graphify update .`（執行 graphify update . 之後仍然出現）
- **重現步驟**：graphify update . 建好圖譜 → commit 一個只改 Markdown 的變更 → agentctl status --brief
- **影響範圍**：所有專案；每次只改文件的 commit（交接、ROADMAP、CHANGELOG）之後都會誤報

## 2. 根本原因

agentctl.graph_staleness 拿 graph.json 的修改時間比最新 commit 的時間；graphify update 只重新解析程式，程式沒變就不改寫 graph.json，所以只改文件的 commit 會一直被當成過期
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

只和最近一次改到程式（Markdown 與 docs/ 以外的檔案）的 commit 比較（相關程式碼註解加 `Refs: ISSUE-049`）

## 4. 防回歸

tests/test_graph_staleness.py::GraphStalenessTest::test_docs_only_commit_does_not_make_the_graph_stale
