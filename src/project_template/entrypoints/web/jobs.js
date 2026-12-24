/**
 * @file Background jobs of the template hub page: start a job through the API and follow it over
 *   server-sent events (SPEC-016), polling `/api/job` when the stream is not available.
 */
import { $, api, createLogger, say, state } from "/core.js";

const logger = createLogger("hub.jobs");

let pollTimer = null;

let afterJob = null;

/**
 * Start a background job and follow its output.
 * @param {string} path API path that starts the job.
 * @param {object} body Request body.
 * @param {string} msgId Message element of the form.
 * @param {function(object):void} [done] Called with the finished job.
 * @returns {Promise<void>} Resolves once the job has started (or failed to start).
 */
export async function startJob(path, body, msgId, done) {
  say(msgId, "");
  try {
    await api("POST", path, body);
    afterJob = done || null;
    $("job").hidden = false;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("job").scrollIntoView({ behavior: still ? "auto" : "smooth", block: "start" });
    follow();
  } catch (err) { say(msgId, err.message, true); }
}

/**
 * Follow the job with server-sent events; fall back to polling when the stream fails (SPEC-016).
 * @returns {void}
 */
export function follow() {
  clearTimeout(pollTimer);
  const source = new EventSource("/api/job/events");
  let shown = null;
  source.addEventListener("job", (event) => { shown = JSON.parse(event.data); render(shown); });
  source.addEventListener("lines", (event) => {
    const part = JSON.parse(event.data);
    if (!shown || shown.id !== part.id) return;
    shown.log = shown.log.concat(part.lines);
    render(shown);
  });
  source.addEventListener("end", (event) => {
    source.close();
    const job = JSON.parse(event.data);
    if (job) finish(job);
  });
  source.addEventListener("error", () => {
    source.close();
    logger.warn("job stream failed; polling instead");
    poll();
  });
}

/**
 * Show a job in the job panel.
 * @param {object} job Job as `/api/job` returns it.
 * @returns {void}
 */
function render(job) {
  $("job").hidden = false;
  $("job-title").textContent = job.title;
  const label = { running: "執行中…", done: "完成", failed: "失敗", cancelled: "已取消" }[job.state];
  $("job-state").textContent = label;
  $("job-state").className = `chip ${job.state === "done" ? "ok" : job.state === "running" ? "warn" : "bad"}`;
  $("job-cancel").hidden = job.state !== "running";
  const log = $("job-log");
  const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
  log.textContent = job.log.join("\n") || "（開始執行…）";
  if (atBottom) log.scrollTop = log.scrollHeight;
  document.querySelectorAll("button.primary, #u-apply").forEach((b) => { b.disabled = job.state === "running"; });
}

/**
 * Show the finished job and run the callback the form passed to `startJob`.
 * @param {object} job The finished job.
 * @returns {void}
 */
function finish(job) {
  render(job);
  if (afterJob) { const cb = afterJob; afterJob = null; cb(job); }
}

/**
 * Refresh the job panel by polling until the job ends (fallback when the event stream fails).
 * @returns {Promise<void>} Resolves after one refresh.
 */
export async function poll() {
  clearTimeout(pollTimer);
  const job = await api("GET", "/api/job").catch(() => null);
  if (!job) return;
  if (job.state === "running") { render(job); pollTimer = setTimeout(poll, 700); return; }
  finish(job);
}

/**
 * Stop the running job (the current step is terminated; no further step starts).
 * @returns {Promise<void>} Resolves once the request was sent.
 */
export async function cancelJob() {
  try {
    await api("POST", "/api/job/cancel");
    logger.info("job cancel requested");
  } catch (err) { say("job-msg", err.message, true); }
}
