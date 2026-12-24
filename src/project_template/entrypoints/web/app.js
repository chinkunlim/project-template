/**
 * @file Entry module of the template hub page (index.html): load the template information, wire every
 *   button and start the background refresh. Loaded as an ES module so the page runs under the strict
 *   Content-Security-Policy `script-src 'self'` (SPEC-006).
 */
import { $, api, ask, checked, createLogger, say, showTab, state } from "/core.js";
import { cancelJob, follow, startJob } from "/jobs.js";
import { drawChoices, pickFolder, previewData, updateAddons } from "/forms.js";
import { drawUpdate, loadOverview, rememberUpdates } from "/projects.js";
import { loadFeedback, submitFeedback } from "/feedback.js";

const logger = createLogger("hub.app");

/**
 * Wire up the buttons and load the template information.
 * @returns {Promise<void>} Resolves when the page is ready.
 */
async function init() {
  try { state.info = await api("GET", "/api/info"); } catch (err) { $("sub").textContent = `無法連到本機服務：${err.message}`; return; }
  $("sub").textContent = `框架 v${state.info.framework_version} · 母版：${state.info.template}`;
  for (const id of ["c-parent", "m-parent", "p-root", "f-root", "u-root"]) $(id).value = state.info.projects_root;
  drawChoices();
  document.querySelectorAll("[role=tab]").forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  document.querySelectorAll("[data-pick]").forEach((b) => { b.onclick = () => pickFolder(b.dataset.pick); });
  $("c-stack").onchange = updateAddons;
  $("c-addons").onchange = updateAddons;
  for (const id of ["c-name", "c-parent", "c-data"]) $(id).addEventListener("input", () => previewData("c"));
  for (const id of ["m-name", "m-parent", "m-data", "m-source"]) $(id).addEventListener("input", () => previewData("m"));
  $("c-data-default").onclick = () => { $("c-data").value = ""; previewData("c"); };
  wireCreateAndMigrate();
  wireOverview();
  wireUpdate();
  $("job-cancel").addEventListener("click", cancelJob);
  window.addEventListener("focus", maybeRefresh);
  document.addEventListener("visibilitychange", maybeRefresh);
  setInterval(refreshOverviewTick, 15000);
  loadOverview();
  follow();
}

/**
 * Wire the 建立專案 and 遷移舊專案 buttons.
 * @returns {void}
 */
function wireCreateAndMigrate() {
  $("c-go").onclick = () => startJob("/api/create", {
    name: $("c-name").value.trim(), parent: $("c-parent").value.trim(), data_dir: $("c-data").value.trim(),
    stack: $("c-stack").value, addons: checked("c-addons"), skills: checked("c-skills"), description: $("c-desc").value.trim(),
    timezone: $("c-tz-field").hidden ? "" : $("c-tz").value.trim(), license: $("c-mit").checked ? "MIT" : "none",
    doctor: $("c-doctor").checked, setup: $("c-setup").checked, check: $("c-check").checked, confirm: true,
  }, "c-msg", (job) => {
    if (job.state === "done") say("job-msg", "✅ 專案已建立，已加入總覽。用 Claude Code / Antigravity / Cursor 打開資料夾，對 Agent 說「開工」。");
    loadOverview();
  });
  $("m-go").onclick = () => startJob("/api/migrate", {
    source: $("m-source").value.trim(), name: $("m-name").value.trim() || $("m-source").value.trim().split("/").pop(),
    parent: $("m-parent").value.trim(), data_dir: $("m-data").value.trim(),
    mode: document.querySelector("input[name=m-mode]:checked").value, stack: $("m-stack").value, confirm: true,
  }, "m-msg", (job) => {
    if (job.state === "done") say("job-msg", "✅ 已建立新專案，已加入總覽。依 docs/migration/MIGRATION.md §4.5 搬資料，再對 Agent 說「繼續遷移」。");
    loadOverview();
  });
}

/**
 * Wire the overview tab: project web services, project table actions, feedback shortcuts.
 * @returns {void}
 */
function wireOverview() {
  $("p-scan").onclick = loadOverview;
  $("w-refresh").onclick = loadOverview;
  $("wl-close").onclick = () => $("web-log-dialog").close();
  $("w-stop-all").onclick = async () => {
    if (!(await ask("要停止所有由總控台啟動的子專案網頁服務以釋放記憶體嗎？"))) return;
    try {
      const res = await api("POST", "/api/web/stop-all", { root: $("p-root").value, confirm: true });
      await loadOverview();
      say("w-msg", `已停止 ${res.stopped.length} 個子專案服務${res.skipped.length ? `（略過 ${res.skipped.length} 個外部啟動）` : ""}`);
    } catch (err) { say("w-msg", err.message, true); }
  };
  $("p-graphify-all").onclick = () => startJob("/api/projects/graphify", { root: $("p-root").value }, "p-msg", () => loadOverview(false));
  $("p-check-updates").onclick = () => startJob("/api/update/preview", { root: $("p-root").value }, "p-msg", (job) => rememberUpdates(job.result));
  $("p-update-all").onclick = async () => {
    if (!(await ask("更新所有「可更新」的專案？專案改過的檔案不會被覆蓋（另存 *.template），有未 commit 修改的專案會略過，不會推送。"))) return;
    startJob("/api/update/apply", { root: $("p-root").value, commit: true, confirm: true }, "p-msg", async (job) => { await loadOverview(); rememberUpdates(job.result); });
  };
  $("p-fetch").onclick = () => startJob("/api/fetch", { root: $("p-root").value }, "p-msg", () => loadOverview(false));
  $("p-add-go").onclick = async () => {
    const path = $("p-add").value.trim();
    if (!path) { say("p-msg", "先選擇既有專案的資料夾", true); return; }
    if (!(await ask(`把 ${path} 加入總覽？（只記錄在母版的 .local/projects.json，不會修改專案）`))) return;
    try {
      const res = await api("POST", "/api/registry/add", { path, confirm: true });
      $("p-add").value = "";
      await loadOverview();
      say("p-msg", res.added ? `✅ 已加入 ${res.name}` : `${res.name} 已在清單中`);
    } catch (err) { say("p-msg", err.message, true); }
  };
  $("p-feedback").onclick = () => { showTab("feedback"); $("f-root").value = $("p-root").value; $("f-scan").click(); };
  $("f-scan").onclick = loadFeedback;
  $("f-add").onclick = submitFeedback;
}

/**
 * Wire the 更新框架 tab.
 * @returns {void}
 */
function wireUpdate() {
  $("u-preview").onclick = () => startJob("/api/update/preview", { root: $("u-root").value }, "u-msg", (job) => drawUpdate(job.result));
  $("u-apply").onclick = async () => {
    if (!(await ask("要更新表格中「可更新」的專案嗎？（不會推送、不會覆蓋專案改過的檔案）"))) return;
    startJob("/api/update/apply", { root: $("u-root").value, commit: $("u-commit").checked, confirm: true }, "u-msg", (job) => drawUpdate(job.result));
  };
}

/**
 * Whether the 總覽 tab is the one on screen.
 * @returns {boolean} True when the overview tab is selected and the page is visible.
 */
function overviewVisible() {
  const projectsTab = document.querySelector('[role=tab][data-tab="projects"]');
  return !document.hidden && Boolean(projectsTab) && projectsTab.getAttribute("aria-selected") === "true";
}

/**
 * Reload the overview when the user comes back to the page (focus / visibility), at most every 3 s.
 * @returns {void}
 */
function maybeRefresh() {
  if (overviewVisible() && Date.now() - state.lastOverviewAt >= 3000) loadOverview(true);
}

/**
 * Periodic overview refresh (every 15 s) while no job is running.
 * @returns {void}
 */
function refreshOverviewTick() {
  if (overviewVisible() && $("job").hidden) loadOverview(true);
}

init();
