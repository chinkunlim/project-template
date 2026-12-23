/**
 * @file Feedback tab of the template hub page: list template feedback across projects, update its status
 *   and add new suggestions.
 */
import { $, api, createLogger, esc, say, state } from "/core.js";
import { loadOverview } from "/projects.js";

const logger = createLogger("hub.feedback");

/**
 * Load all feedback suggestions across tracked projects and wire inline status action buttons.
 * @returns {Promise<void>} Resolves once rendered.
 */
export async function loadFeedback() {
  try {
    const data = await api("GET", `/api/feedback?root=${encodeURIComponent($("f-root").value)}&all=${$("f-all").checked ? 1 : 0}`);
    state.feedbackItems = data.items || [];
    say("f-msg", `掃描 ${data.scanned} 個專案，共 ${state.feedbackItems.length} 條。可直接在右側按鈕切換狀態。`);
    $("f-table").innerHTML = state.feedbackItems.length  // guard: allow[UntrustedHtml] 文字欄位都經過 esc()，idx 是索引
      ? "<tr><th>日期</th><th>專案</th><th>建議</th><th>來源</th><th>狀態</th><th>操作</th></tr>" + state.feedbackItems.map((i, idx) => `
        <tr><td>${esc(i.date)}</td><td>${esc(i.project)}<br><span class="hint">v${esc(i.version)}</span></td><td>${esc(i.text)}<br><span class="hint">${esc(i.file)}</span></td>
        <td>${esc(i.source)}</td><td><span class="chip ${i.status.startsWith("已採用") ? "ok" : (i.status.startsWith("待決定") ? "warn" : "")}">${esc(i.status)}</span></td>
        <td><div class="row">
          <button class="small" data-fb-idx="${idx}" data-fb-status="已採用">已採用</button>
          <button class="small" data-fb-idx="${idx}" data-fb-status="不採用">不採用</button>
          <button class="small" data-fb-idx="${idx}" data-fb-status="待決定">待決定</button>
        </div></td></tr>`).join("")
      : "";
    $("f-table").querySelectorAll("[data-fb-status]").forEach((b) => {
      b.onclick = async () => {
        const item = state.feedbackItems[Number(b.dataset.fbIdx)];
        if (!item) return;
        try {
          await api("POST", "/api/feedback/status", {
            file: item.file, text: item.text, date: item.date, status: b.dataset.fbStatus, confirm: true,
          });
          await Promise.all([loadFeedback(), loadOverview(true)]);
          say("f-msg", `已將 [${item.project}] 的建議狀態更新為「${b.dataset.fbStatus}」`);
        } catch (err) { say("f-msg", err.message, true); }
      };
    });
  } catch (err) { say("f-msg", err.message, true); }
}

/**
 * Append a new suggestion into the selected project's docs/TEMPLATE_FEEDBACK.md.
 * @returns {Promise<void>} Resolves once written and refreshed.
 */
export async function submitFeedback() {
  const project = $("f-project").value;
  const text = $("f-text").value.trim();
  const source = $("f-source").value.trim() || "master-hub";
  if (!project || !text) { say("f-msg", "請先選擇專案並填入建議內容", true); return; }
  try {
    const res = await api("POST", "/api/feedback/add", {
      project, root: $("f-root").value, text, source, confirm: true,
    });
    $("f-text").value = "";
    await Promise.all([loadFeedback(), loadOverview(true)]);
    say("f-msg", `✅ 已寫入 ${res.project} 的 TEMPLATE_FEEDBACK.md`);
  } catch (err) { say("f-msg", err.message, true); }
}
