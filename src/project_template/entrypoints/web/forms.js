/**
 * @file Create / migrate forms of the template hub page: folder picking, stack and add-on choices, and
 *   the data-folder preview.
 */
import { $, api, createLogger, esc, state } from "/core.js";

const logger = createLogger("hub.forms");

export const STACKS = {
  python: "Python（預設）", node: "Node.js", gas: "Google Apps Script（實驗性）", go: "Go（實驗性）", rust: "Rust（實驗性）",
  generic: "通用（沒有語言範本）", both: "Python + 網頁", all: "Python + 網頁 + GAS（實驗性）", mobile: "只有手機 App（Expo，實驗性）",
};

export const ADDONS = {
  web: "網頁（web/ 純 HTML+CSS+JS）", gas: "Google Apps Script（gas/，實驗性）", mobile: "手機 App（mobile/ Expo，實驗性）",
  api: "HTTP API（FastAPI，只綁 127.0.0.1）", db: "資料庫（SQLAlchemy + Alembic + SQLite）",
  ollama: "本機模型（Ollama client + 硬體檢查）", evals: "輸出品質評估",
};

/**
 * Let the user choose a folder: the macOS dialog when available, otherwise the built-in browser.
 * @param {string} inputId Text field that receives the chosen path.
 * @returns {Promise<void>} Resolves when a folder was chosen or the dialog was cancelled.
 */
export async function pickFolder(inputId) {
  const start = $(inputId).value || state.info.projects_root;
  if (state.info.native_picker) {
    try {
      const res = await api("POST", "/api/pick-folder", { prompt: "選擇資料夾", start });
      if (res.path) { $(inputId).value = res.path; $(inputId).dispatchEvent(new Event("input")); }
      return;
    } catch (err) { logger.warn("native folder picker failed, using the built-in browser:", err.message); }
  }
  await openBrowser(inputId, start);
}

/**
 * Built-in folder browser (used when the native dialog is not available).
 * @param {string} inputId Text field that receives the chosen path.
 * @param {string} start Folder to show first.
 * @returns {Promise<void>} Resolves when the dialog closes.
 */
export async function openBrowser(inputId, start) {
  const dialog = $("browser");
  /**
   * Show the sub-folders of one folder.
   * @param {string} path Folder to list.
   * @returns {Promise<void>} Resolves when the list is drawn.
   */
  const load = async (path) => {
    try {
      const data = await api("GET", `/api/dirs?path=${encodeURIComponent(path)}`);
      $("b-path").value = data.path;
      $("b-up").onclick = () => load(data.parent);
      $("b-list").innerHTML = data.dirs.map((d) => `<li><button data-dir="${esc(d)}">📁 ${esc(d)}</button></li>`).join("") || "<li class='hint'>（沒有子資料夾）</li>";
      $("b-list").querySelectorAll("[data-dir]").forEach((b) => { b.onclick = () => load(`${data.path}/${b.dataset.dir}`); });
    } catch (err) { $("b-list").innerHTML = `<li class="hint">${esc(err.message)}</li>`; }
  };
  $("b-path").onchange = () => load($("b-path").value);
  $("b-cancel").onclick = () => dialog.close();
  $("b-ok").onclick = () => { $(inputId).value = $("b-path").value; $(inputId).dispatchEvent(new Event("input")); dialog.close(); };
  await load(start);
  dialog.showModal();
}

/**
 * Draw the stack choices and add-on / skill checkboxes.
 * @returns {void}
 */
export function drawChoices() {
  $("c-stack").innerHTML = state.info.stacks.map((s) => `<option value="${esc(s)}">${esc(STACKS[s] || s)}</option>`).join("");
  $("m-stack").innerHTML = `<option value="">自動偵測</option>` + $("c-stack").innerHTML;  // guard: allow[UntrustedHtml] 複製上一行已跳脫的選項
  $("c-addons").innerHTML = state.info.addons.map((a) => `<label class="check" data-addon="${esc(a)}"><input type="checkbox" value="${esc(a)}">${esc(ADDONS[a] || a)}</label>`).join("");
  const optional = state.info.skills.filter((s) => s.tier === "optional");
  $("c-skills").innerHTML = optional.map((s) => `<label class="check"><input type="checkbox" value="${esc(s.name)}"><span><code>${esc(s.name)}</code><br><span class="hint">${esc(s.trigger)}</span></span></label>`).join("") || "<span class='hint'>（沒有選用的 skills）</span>";
  updateAddons();
}

/**
 * Disable add-ons that do not fit the chosen stack (api / db / ollama need Python).
 * @returns {void}
 */
export function updateAddons() {
  const stack = $("c-stack").value;
  const python = ["python", "both", "all"].includes(stack);
  document.querySelectorAll("[data-addon]").forEach((label) => {
    const box = label.querySelector("input");
    const off = state.info.python_only.includes(box.value) && !python;
    box.disabled = off;
    if (off) box.checked = false;
    label.classList.toggle("disabled", off);
  });
  const gas = stack === "gas" || stack === "all" || $("c-addons").querySelector("input[value=gas]").checked;
  $("c-tz-field").hidden = !gas;
}

/**
 * Show the project folder and how the data folder will be stored.
 * @param {string} prefix `c` (create) or `m` (migrate).
 * @returns {Promise<void>} Resolves when the preview is drawn.
 */
export async function previewData(prefix) {
  const name = $(`${prefix}-name`).value.trim() || (prefix === "m" ? ($("m-source").value.split("/").pop() || "") : "");
  const parent = $(`${prefix}-parent`).value.trim();
  if (prefix === "c") $("c-target").textContent = name && parent ? `將建立：${parent}/${name}` : "";
  if (!name || !parent) { $(`${prefix}-data-preview`).textContent = ""; return; }
  try {
    const p = await api("POST", "/api/data-preview", { name, parent, data_dir: $(`${prefix}-data`).value.trim() });
    $(`${prefix}-data-preview`).textContent = `資料會放在：${p.absolute}　→ 設定值 DATA_DIR=${p.stored}（${p.where}）`;
  } catch (err) { $(`${prefix}-data-preview`).textContent = err.message; }
}
