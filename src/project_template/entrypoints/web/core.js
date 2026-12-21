/**
 * @file Shared helpers of the template hub page: module logger, page state, DOM shortcut, in-page confirm
 *   dialog, JSON API calls and message / escaping helpers.
 */

/**
 * Create a module logger that prefixes every line with the module name (RULE-CORE-012).
 * Never pass secrets or personal data; the hub only logs paths, status codes and error messages.
 * @param {string} name Module name shown in each line.
 * @returns {{debug: Function, info: Function, warn: Function, error: Function}} Console-backed logger.
 */
export function createLogger(name) {
  const tag = `[${name}]`;
  return {
    debug: (...args) => console.debug(tag, ...args),
    info: (...args) => console.info(tag, ...args),
    warn: (...args) => console.warn(tag, ...args),
    error: (...args) => console.error(tag, ...args),
  };
}

const logger = createLogger("hub");

/** Page state shared by the modules (template info, overview rows, update preview, feedback items). */
export const state = { info: null, overview: [], updates: {}, feedbackItems: [], lastOverviewAt: 0 };

/**
 * Shortcut for document.getElementById.
 * @param {string} id Element id.
 * @returns {HTMLElement} The element.
 */
export const $ = (id) => document.getElementById(id);

/**
 * Ask the user to confirm an action in the page's own dialog instead of the browser's native dialog (SPEC-006 R4).
 * Focus starts on 「取消」; Esc or 「取消」 answers false, 「確定」 answers true.
 * @param {string} message Question shown to the user (plain text; line breaks are kept).
 * @returns {Promise<boolean>} Whether the user confirmed.
 */
export function ask(message) {
  const dialog = $("ask");
  $("ask-text").textContent = message;
  return new Promise((resolve) => {
    /**
     * Close the dialog and answer the question.
     * @param {boolean} ok Whether the user confirmed.
     * @returns {void}
     */
    const finish = (ok) => { dialog.close(); resolve(ok); };
    $("ask-yes").onclick = () => finish(true);
    $("ask-no").onclick = () => finish(false);
    dialog.oncancel = (event) => { event.preventDefault(); finish(false); };
    dialog.showModal();
    $("ask-no").focus();
  });
}

/**
 * Call the local JSON API.
 * @param {string} method HTTP method.
 * @param {string} path API path such as /api/info.
 * @param {object} [body] JSON body for POST.
 * @returns {Promise<any>} Decoded JSON; throws Error with the server's message on failure.
 */
export async function api(method, path, body) {
  const res = await fetch(path, {
    method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    logger.warn(`${method} ${path} -> ${res.status}`);
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

/**
 * Show a message under a form.
 * @param {string} id Message element id.
 * @param {string} text Message text.
 * @param {boolean} [isError] Style as an error.
 * @returns {void}
 */
export function say(id, text, isError) {
  $(id).textContent = text;
  $(id).classList.toggle("err", Boolean(isError));
}

/**
 * Escape text for HTML.
 * @param {any} value Value to show.
 * @returns {string} Escaped text.
 */
export function esc(value) {
  return String(value ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

/**
 * Switch the visible tab.
 * @param {string} name Tab name (data-tab value).
 * @returns {void}
 */
export function showTab(name) {
  document.querySelectorAll("[role=tab]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
  document.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== name; });
}

/**
 * Collect the checked values inside a container.
 * @param {string} id Container id.
 * @returns {string[]} Checked values.
 */
export function checked(id) {
  return [...$(id).querySelectorAll("input:checked")].map((b) => b.value);
}
