/**
 * @file Background jobs of the template hub page: start a job through the API and poll the job panel
 *   until it ends.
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
    $("job").scrollIntoView({ behavior: "smooth", block: "start" });
    poll();
  } catch (err) { say(msgId, err.message, true); }
}

/**
 * Refresh the job panel until the job ends.
 * @returns {Promise<void>} Resolves after one refresh.
 */
export async function poll() {
  clearTimeout(pollTimer);
  const job = await api("GET", "/api/job").catch(() => null);
  if (!job) return;
  $("job").hidden = false;
  $("job-title").textContent = job.title;
  const label = { running: "執行中…", done: "完成", failed: "失敗" }[job.state];
  $("job-state").textContent = label;
  $("job-state").className = `chip ${job.state === "done" ? "ok" : job.state === "failed" ? "bad" : "warn"}`;
  const log = $("job-log");
  const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
  log.textContent = job.log.join("\n") || "（開始執行…）";
  if (atBottom) log.scrollTop = log.scrollHeight;
  document.querySelectorAll("button.primary, #u-apply").forEach((b) => { b.disabled = job.state === "running"; });
  if (job.state === "running") { pollTimer = setTimeout(poll, 700); return; }
  if (afterJob) { const cb = afterJob; afterJob = null; cb(job); }
}
