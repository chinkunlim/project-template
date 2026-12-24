/**
 * @file Overview tab of the template hub page: project table, quick-launch cards for project web
 *   services, and the framework-update tables.
 */
import { $, api, ask, createLogger, esc, say, showTab, state } from "/core.js";
import { startJob } from "/jobs.js";

const logger = createLogger("hub.projects");

/**
 * Refresh the project dropdown used by the feedback creation form.
 * @param {object[]} rows Projects from /api/overview.
 * @returns {void}
 */
export function populateFeedbackProjects(rows) {
  const sel = $("f-project");
  if (!sel) return;
  const prev = sel.value;
  const live = rows.filter((r) => r.exists).map((r) => `<option value="${esc(r.name)}">${esc(r.name)}</option>`);
  live.push('<option value="master">01 project_template（母版）</option>');
  sel.innerHTML = live.join("");  // guard: allow[UntrustedHtml] live 的每一項都在上面用 esc() 組好
  if (prev && [...sel.options].some((o) => o.value === prev)) sel.value = prev;
}

/**
 * Load the overview of every tracked project and draw it.
 * @param {boolean} [silent] Skip clearing/flashing status text for background refreshes.
 * @returns {Promise<void>} Resolves when the table is drawn.
 */
export async function loadOverview(silent) {
  const isSilent = silent === true;
  if (!isSilent) say("p-msg", "讀取中…");
  try {
    state.overview = await api("GET", `/api/overview?root=${encodeURIComponent($("p-root").value)}`);
    state.lastOverviewAt = Date.now();
    drawLauncher(state.overview);
    drawProjects(state.overview);
    populateFeedbackProjects(state.overview);
    if (!isSilent) say("p-msg", "");
  } catch (err) {
    if (!isSilent) say("p-msg", err.message, true);
  }
}

/**
 * Draw the quick-launch cards for projects that expose a FastAPI web service.
 * @param {object[]} rows Projects from /api/overview (with optional `web` metadata).
 * @returns {void}
 */
export function drawLauncher(rows) {
  const services = rows.filter((r) => r.exists && r.web).map((r) => r.web);
  const runningCount = services.filter((s) => s.running).length;
  $("w-summary").textContent = `運行中 ${runningCount} / ${services.length}`;
  $("w-summary").className = `chip ${runningCount ? "ok" : ""}`;
  $("w-stop-all").hidden = !services.some((s) => s.running && s.managed);
  if (!services.length) {
    $("w-cards").innerHTML = "<span class='hint'>目前追蹤專案中未偵測到 FastAPI 網頁服務。</span>";
    return;
  }
  $("w-cards").innerHTML = services.map((s) => {  // guard: allow[UntrustedHtml] 卡片裡的 ${} 都經過 esc()，stateLabel／chipCls 是固定文字
    const stateLabel = s.running ? (s.managed ? `運行中 (PID ${esc(s.pid)})` : "運行中（外部）") : "未啟動";
    const chipCls = s.running ? "ok" : "";
    const mainBtn = s.running
      ? `<button class="small primary" data-web-open="${esc(s.url)}">開啟頁面</button>`
      : `<button class="small primary" data-web-start="${esc(s.path)}" data-name="${esc(s.name)}">啟動並開啟</button>`;
    const stopBtn = s.running && s.managed
      ? `<button class="small" data-web-stop="${esc(s.path)}" data-name="${esc(s.name)}">停止</button>`
      : "";
    return `<div class="launcher-card">
      <div>
        <div class="launcher-card-head"><strong>${esc(s.name)}</strong><span class="chip ${chipCls}">${stateLabel}</span></div>
        <div class="hint mt4"><code>${esc(s.url)}</code></div>
      </div>
      <div class="row">${mainBtn}${stopBtn}<button class="small" data-web-log="${esc(s.path)}" data-name="${esc(s.name)}">Log</button></div>
    </div>`;
  }).join("");
  wireLauncherButtons();
}

/**
 * Open a project web server (starting it in the background if needed) and navigate to it.
 * @param {string} path Absolute project folder.
 * @param {string} name Project name for waiting screen and status text.
 * @returns {Promise<void>} Resolves after launch and overview refresh.
 */
export async function launchProjectWeb(path, name) {
  say("w-msg", `正在啟動 ${name}…`);
  const popup = window.open("about:blank", "_blank");
  if (popup) {
    popup.document.title = `正在啟動 ${name}…`;
    popup.document.body.innerHTML = `<p>正在啟動 <strong>${esc(name)}</strong>，請稍候…</p>`;
  }
  try {
    const res = await api("POST", "/api/web/start", { path, root: $("p-root").value, confirm: true });
    if (popup && !popup.closed) popup.location.href = res.url;
    else window.open(res.url, "_blank", "noopener");
    await loadOverview();
    say("w-msg", `${res.name} 已就緒：${res.url}`);
  } catch (err) {
    if (popup && !popup.closed) popup.close();
    say("w-msg", err.message, true);
    await loadOverview();
  }
}

/**
 * Stop one Hub-managed child project web service and refresh overview.
 * @param {string} path Absolute project folder.
 * @param {string} name Project name for feedback text.
 * @returns {Promise<void>} Resolves after stop completes.
 */
export async function stopProjectWeb(path, name) {
  say("w-msg", `正在停止 ${name}…`);
  try {
    const res = await api("POST", "/api/web/stop", { path, root: $("p-root").value, confirm: true });
    await loadOverview();
    say("w-msg", `${res.name}：${res.message}`);
  } catch (err) { say("w-msg", err.message, true); }
}

/**
 * Open the modal log viewer for a child project's web launcher log.
 * @param {string} path Absolute project folder.
 * @param {string} name Project name.
 * @returns {Promise<void>} Resolves when modal is displayed.
 */
export async function openWebLogs(path, name) {
  try {
    const res = await api("GET", `/api/web/logs?path=${encodeURIComponent(path)}&root=${encodeURIComponent($("p-root").value)}`);
    $("wl-title").textContent = `${name} — 啟動日誌`;
    $("wl-meta").textContent = res.log_file;
    $("wl-body").textContent = (res.lines || []).join("\n") || "（尚無啟動紀錄）";
    $("web-log-dialog").showModal();
  } catch (err) { say("w-msg", err.message, true); }
}

/**
 * Bind click handlers inside the `#w-cards` quick launcher grid.
 * @returns {void}
 */
export function wireLauncherButtons() {
  $("w-cards").querySelectorAll("[data-web-open]").forEach((b) => { b.onclick = () => window.open(b.dataset.webOpen, "_blank", "noopener"); });
  $("w-cards").querySelectorAll("[data-web-start]").forEach((b) => { b.onclick = () => launchProjectWeb(b.dataset.webStart, b.dataset.name); });
  $("w-cards").querySelectorAll("[data-web-stop]").forEach((b) => { b.onclick = () => stopProjectWeb(b.dataset.webStop, b.dataset.name); });
  $("w-cards").querySelectorAll("[data-web-log]").forEach((b) => { b.onclick = () => openWebLogs(b.dataset.webLog, b.dataset.name); });
}

/**
 * Describe a project's GitHub state.
 * @param {object} r Project status from /api/overview.
 * @returns {string} HTML chip.
 */
export function githubChip(r) {
  if (!r.upstream) return `<span class="chip warn">沒有遠端分支</span>`;
  const parts = [];
  if (r.ahead) parts.push(`<span class="chip warn">未推送 ${r.ahead}</span>`);
  if (r.behind) parts.push(`<span class="chip warn">落後 ${r.behind}</span>`);
  return parts.join(" ") || `<span class="chip ok">已同步</span>`;
}

/**
 * Render tasks and Graphify chips for one project row.
 * @param {object} r Project status from /api/overview.
 * @returns {string} HTML chips.
 */
export function taskGraphCell(r) {
  const t = r.tasks || { count: 0, items: [] };
  const tTip = (t.items || []).map((x) => `${x.id}: ${x.title} (${x.status})`).join("\n");
  const taskChip = t.count
    ? `<span class="chip warn" title="${esc(tTip)}">${t.count} 待辦</span>`
    : `<span class="chip ok">0 待辦</span>`;
  const g = r.graphify || { ready: false, updated_at: "" };
  const shortDate = g.updated_at ? g.updated_at.slice(5, 16) : "";
  const gChip = g.ready
    ? `<span class="chip ok" title="Graphify 更新時間：${esc(g.updated_at)}">圖譜 ${esc(shortDate)}</span>`
    : `<span class="chip">未建圖譜</span>`;
  return `${taskChip}<br>${gChip}`;
}

/** Commands offered for every project row: [command, button label]. */
const PROJECT_ACTIONS = [["status", "狀態"], ["scan", "掃描"], ["doctor", "doctor"], ["doctor-fix", "doctor --fix"], ["check", "check"], ["sync", "sync"], ["setup", "安裝依賴"]];

/**
 * Draw the summary chips above the overview table.
 * @param {object[]} rows Projects from /api/overview.
 * @returns {number} How many projects can take a framework update.
 */
function drawProjectSummary(rows) {
  const live = rows.filter((r) => r.exists);
  const updates = live.filter((r) => (state.updates[r.path] || "").startsWith("可更新")).length;
  $("p-summary").innerHTML = [  // guard: allow[UntrustedHtml] 只有固定文字與計數
    `<span class="chip">${live.length} 個專案</span>`,
    `<span class="chip ${live.some((r) => r.dirty) ? "warn" : "ok"}">${live.filter((r) => r.dirty).length} 個有未 commit 修改</span>`,
    `<span class="chip ${live.some((r) => r.ahead) ? "warn" : "ok"}">${live.filter((r) => r.ahead).length} 個未推送</span>`,
    `<span class="chip ${live.some((r) => r.open_feedback) ? "warn" : "ok"}">${live.reduce((n, r) => n + (r.open_feedback || 0), 0)} 條待決定建議</span>`,
    Object.keys(state.updates).length ? `<span class="chip ${updates ? "warn" : "ok"}">${updates} 個可更新框架</span>` : "",
  ].join("");
  return updates;
}

/** Fleet-health labels (SPEC-022 R5): CSS class and text per CI result. */
const CI_LABEL = {
  success: ["ok", "CI 通過"], failure: ["bad", "CI 失敗"], cancelled: ["warn", "CI 取消"], running: ["warn", "CI 執行中"],
  none: ["", "沒有 CI"], unknown: ["", "CI 狀態未知"],
};
const STUCK_LABEL = {
  autosave: "卡住：只有對話自動存檔未提交（update_all 會先提交它）",
  changes: "有未提交的修改：更新會略過這個專案",
};
const LIFECYCLE_LABEL = { paused: "已暫停（不更新）", archived: "已結束（不更新）" };

/**
 * Fleet health of one project: releases behind, CI result, stuck, lifecycle (SPEC-022 R5).
 * Every state has a text label, not only a colour.
 * @param {object} r Row from /api/overview.
 * @returns {string} HTML with fixed labels only (numbers and known words).
 */
function healthCell(r) {
  const lag = Number(r.version_lag || 0);
  const [ciClass, ciText] = CI_LABEL[r.ci] || CI_LABEL.unknown;
  const parts = [lag ? `<span class="chip warn">落後 ${lag} 版</span>` : `<span class="chip ok">最新</span>`,
    `<span class="chip ${ciClass}">${ciText}</span>`];
  if (STUCK_LABEL[r.stuck]) parts.push(`<span class="chip warn">${STUCK_LABEL[r.stuck]}</span>`);
  if (LIFECYCLE_LABEL[r.lifecycle]) parts.push(`<span class="chip">${LIFECYCLE_LABEL[r.lifecycle]}</span>`);
  return parts.join("<br>");
}

/**
 * One row of the overview table.
 * @param {object} r Project from /api/overview.
 * @returns {string} Table row HTML (every value escaped).
 */
function projectRow(r) {
  const actions = PROJECT_ACTIONS;
  if (!r.exists) {
    return `<tr><td><strong>${esc(r.name)}</strong><br><span class="hint">${esc(r.path)}</span></td>
      <td colspan="8"><span class="chip bad">找不到資料夾（可能已搬移或刪除）</span></td>
      <td><button class="small" data-forget="${esc(r.path)}">從清單移除</button></td></tr>`;
  }
  const update = state.updates[r.path];
  const webCell = r.web ? `<span class="chip ${r.web.running ? "ok" : ""}">:${esc(r.web.port)} ${r.web.running ? "開" : "關"}</span>` : `<span class="hint">—</span>`;
  return `<tr><td><strong>${esc(r.name)}</strong> <span class="hint">${esc([r.stack, ...(r.addons || [])].filter(Boolean).join(" + "))}</span>
    ${r.source === "registry" ? ` <span class="chip">其他位置</span>` : ""}<br><span class="hint">${esc(r.path)}</span>
    <br><span class="hint">${esc(r.last_commit)}</span></td>
    <td>${healthCell(r)}</td>
    <td>${webCell}</td>
    <td>${taskGraphCell(r)}</td>
    <td>v${esc(r.version)}${update ? `<br><span class="chip ${update.startsWith("可更新") ? "warn" : "ok"}">${esc(update)}</span>` : ""}</td>
    <td>${r.dirty ? `<span class="chip warn">${r.dirty} 個未 commit</span>` : `<span class="chip ok">乾淨</span>`}</td>
    <td>${githubChip(r)}</td>
    <td>${r.open_feedback ? `<span class="chip warn">${r.open_feedback} 條待決定</span>` : `<span class="hint">—</span>`}</td>
    <td>${r.mcp ? `<span class="chip ok">MCP</span>` : `<span class="hint">—</span>`}</td>
    <td><div class="row">${actions.map(([c, t]) => `<button class="small" data-cmd="${c}" data-path="${esc(r.path)}">${t}</button>`).join("")}
      <button class="small" data-graphify="${esc(r.path)}">更新圖譜</button>
      <button class="small" data-add-fb="${esc(r.name)}">+回饋</button>
      ${r.ahead && r.upstream ? `<button class="small" data-push="${esc(r.path)}" data-n="${r.ahead}">推送 ${r.ahead}</button>` : ""}
      ${state.info.native_picker ? `<button class="small" data-reveal="${esc(r.path)}">Finder</button>` : ""}</div></td></tr>`;
}

/**
 * Wire the buttons inside the overview table (commands, graph, feedback, push, forget, reveal).
 * @returns {void}
 */
function wireProjectTable() {
  $("p-table").querySelectorAll("[data-cmd]").forEach((b) => {
    b.onclick = async () => {
      const writes = ["doctor-fix", "setup", "sync"].includes(b.dataset.cmd);
      if (writes && !(await ask(`在 ${b.dataset.path} 執行 agentctl ${b.dataset.cmd.replace("-", " --")}？`))) return;
      startJob("/api/project-command", { path: b.dataset.path, command: b.dataset.cmd, confirm: writes }, "p-msg", () => loadOverview(false));
    };
  });
  $("p-table").querySelectorAll("[data-graphify]").forEach((b) => {
    b.onclick = () => startJob("/api/projects/graphify", { path: b.dataset.graphify, root: $("p-root").value }, "p-msg", () => loadOverview(false));
  });
  $("p-table").querySelectorAll("[data-add-fb]").forEach((b) => {
    b.onclick = () => {
      showTab("feedback");
      $("f-root").value = $("p-root").value;
      populateFeedbackProjects(state.overview);
      $("f-project").value = b.dataset.addFb;
      $("f-scan").click();
      $("f-text").focus();
    };
  });
  $("p-table").querySelectorAll("[data-push]").forEach((b) => {
    b.onclick = async () => {
      if (!(await ask(`把 ${b.dataset.n} 個 commit 推送到 GitHub？\n${b.dataset.push}`))) return;
      startJob("/api/push", { path: b.dataset.push, confirm: true }, "p-msg", () => loadOverview(false));
    };
  });
  $("p-table").querySelectorAll("[data-forget]").forEach((b) => {
    b.onclick = async () => { await api("POST", "/api/registry/forget", { path: b.dataset.forget }); loadOverview(false); };
  });
  $("p-table").querySelectorAll("[data-reveal]").forEach((b) => { b.onclick = () => api("POST", "/api/reveal", { path: b.dataset.reveal }); });
}

/**
 * Draw the overview table and the summary chips.
 * @param {object[]} rows Projects from /api/overview.
 * @returns {void}
 */
export function drawProjects(rows) {
  const updates = drawProjectSummary(rows);
  $("p-update-all").hidden = !updates;
  if (!rows.length) { $("p-table").innerHTML = "<tr><td class='hint'>還沒有用母版建立的專案。</td></tr>"; return; }
  $("p-table").innerHTML = "<tr><th>專案</th><th>健康</th><th>Web</th><th>任務 / 圖譜</th><th>框架</th><th>本機</th><th>GitHub</th><th>建議</th><th>AI 工具</th><th>動作</th></tr>"
    + rows.map(projectRow).join("");
  wireProjectTable();
}

/**
 * Remember the update preview per project and redraw the overview.
 * @param {object[]} rows Rows from the update preview job.
 * @returns {void}
 */
export function rememberUpdates(rows) {
  state.updates = Object.fromEntries((rows || []).map((r) => [r.path, r.status]));
  drawProjects(state.overview);
}

/**
 * Draw the update preview table.
 * @param {object[]} rows Rows from the update preview job.
 * @returns {void}
 */
export function drawUpdate(rows) {
  if (!rows || !rows.length) { $("u-table").innerHTML = "<tr><td class='hint'>沒有找到專案。</td></tr>"; $("u-apply-row").hidden = true; return; }
  $("u-table").innerHTML = "<tr><th>專案</th><th>版本</th><th>更新</th><th>新增</th><th>衝突</th><th>母版已移除</th><th>狀態</th></tr>" + rows.map((r) =>  // guard: allow[UntrustedHtml] 文字欄位都經過 esc()，其餘是計數
    `    <tr><td>${esc(r.name)}</td><td>v${esc(r.current)} → v${esc(r.target)}</td><td>${r.update}</td><td>${r.add}</td><td>${r.conflict}</td>
    <td>${r.removed}${r.removed_files.length ? `<br><span class="hint">${r.removed_files.map(esc).join("<br>")}</span>` : ""}</td><td>${esc(r.status)}</td></tr>`).join("");
  $("u-apply-row").hidden = !rows.some((r) => r.status.startsWith("可更新"));
}
