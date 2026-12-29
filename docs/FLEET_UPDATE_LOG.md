# 車隊更新紀錄（母版發版後更新各專案）

> 每次母版發版、用 `update_all` 更新各專案後，在這裡加一列。ROADMAP R-13 只保留指向這份紀錄的連結（2026-12-24 第三次深度檢查：原本全部寫在 R-13 一格裡，已經無法閱讀）。

| 日期 | 版本 | 主要內容 | 已更新的專案 | 推送 | 備註 |
|---|---|---|---|---|---|
| 2026-12-23 | v3.20.1 | ISSUE-049：只改文件的 commit 不再誤報 graphify 圖譜過期 | video-studio、junior-project-hub、ndhu-course-rush、wk13、gemini-notebook-study-studio、chhskel_teacher | 前五個已推送；chhskel 只在本機 | ndhu CI 通過；其他四個的紅燈是專案自己的檢查，各列在專案 ROADMAP。literature-parser 暫停；notebooklm-batch-studio、literature-fetch、note-studio 已終止 |
| 2026-12-23 | v3.21.0 | SPEC-019 防提示注入 | video、junior、ndhu、wk13、chhskel、gemini | 稍後與 v3.21.1 一起推送 | gemini 的 2 個衝突自動合併，commit 被 pre-commit 擋下，改用 --paths 只提交框架檔（52c42db）；新檢查只在 video-studio 抓到 14 筆 [UntrustedHtml]（專案自己的程式） |
| 2026-12-23 | v3.21.1 | ISSUE-050：deny 清單的管線規則比對不到 | 同上六個 | video、junior、ndhu、wk13、gemini | gemini 手動提交框架檔（7220813） |
| 2026-12-23 | v3.21.2 | ISSUE-051、052：update_all 跑專案自己的 sync；任務卡不擋更新 commit | video、junior、ndhu、wk13、chhskel | 前四個已推送 | deny 清單（13 項）實際寫進各專案；gemini 有那邊對話的未提交紀錄而略過 |
| 2026-12-23 | v3.21.3 | ISSUE-053：新核心規則補進新格式 AGENTS.md | 同上五個 | 前四個已推送 | RULE-CORE-017 補在 RULE-CORE-016 之後；gemini 仍略過 |
| 2026-12-24 | v3.22.0 | SPEC-021 Bash 守門 hook、SPEC-020 測試資料集、ISSUE-054 | 同上五個 | 前四個已推送 | 專案內實測 `git -C . push --force` 被擋、`git status` 放行 |
| 2026-12-24 | v3.23.0 | ISSUE-055～058 | 同上五個 | 前四個經使用者同意推送 | 專案內實測 `git push --no-verify` 被擋 |
| 2026-12-24 | v3.24.0 | ISSUE-059～061、update_all `--only`／lifecycle | video、junior、ndhu、wk13、chhskel、gemini | 待使用者同意 | gemini 由 update_all 先提交對話自動存檔再更新，從 v3.21.1 追上 |
| 2026-12-24 | v3.25.0 | 第三次深度檢查：ADR-017～023、SPEC-022、ISSUE-062～063 | video、junior、ndhu、wk13、chhskel、gemini | 待使用者同意（含 v3.24.0 的更新 commit） | 各專案都有 MCP confirm hook、推送改為確認框、docs/history 移出 git；secrets check 顯示 ndhu、gemini、wk13 的 `.env` 有秘密（只列名稱） |
| 2026-12-25 | v3.26.0 | 第四次深度檢查：25 個檢查角色（SPEC-023）、ISSUE-064～073 | （無） | - | CI 在所有平台失敗（coverage 資料檔留在 checkout，ISSUE-074），沒有更新任何專案，改發 v3.26.1 |
| 2026-12-25 | v3.26.1 | ISSUE-074：CI 的 coverage 資料改放 runner.temp | video、junior、ndhu、wk13、chhskel、gemini | 前五個已推送；chhskel 只在本機 | Release 手動補建，說明一併列出 v3.26.0 |
| 2026-12-26 | v3.26.2 | 第五次深度檢查：ISSUE-075 守門、076 遮蔽規則、077 發版教訓 | 同上六個 | 前五個已推送 | 五個專案的 ROADMAP 引用母版才有的 ADR-024 而斷鏈，手動改文字後提交（根因在 ISSUE-078 修好） |
| 2026-12-26 | v3.26.3 | 多角色檢查：ISSUE-078 舊專案 log 遮蔽、對話紀錄保留、網路逾時 | 同上六個 | 前五個已推送 | update 自動放入 redaction.py（junior 沒有 logging_setup）；五個專案經確認框執行 `redaction adopt --yes`，測試通過後提交 |
| 2026-12-29 | v3.26.4 | 見 CHANGELOG.md v3.26.4 | wk13、chhskel_teacher、junior-project-hub、ndhu-course-rush、video-studio | 待使用者同意 | gemini-notebook-study-studio：⏭️ 略過：有未 commit 的修改，先 commit 再更新；literature-parser：⏭️ 略過：專案 lifecycle = paused；notebooklm-batch-studio：⏭️ 略過：專案 lifecycle = archived；newp：⏭️ 略過：有未 commit 的修改，先 commit 再更新 |
