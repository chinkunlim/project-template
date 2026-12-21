/**
 * @file Browser acceptance probe for the template hub page under its strict CSP (SPEC-006 S7, SPEC-007 R3.5).
 *
 * How to use (Claude's built-in browser, or any DevTools console):
 *   1. Start the hub: preview_start "template-web-ui" (http://127.0.0.1:8766/).
 *   2. Pass this whole file to javascript_tool (it is one async expression; the result is returned).
 *   3. Expect `violations: []` and `errors: []`; `tabs` lists each tab and whether its panel showed.
 *
 * Safe to run on real data: it only switches tabs and opens the confirm dialog, answering 取消.
 * It never clicks 選擇… (that can open the operating system's folder picker) or any action button.
 */
(async () => {
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const violations = [];
  const errors = [];
  const onViolation = (e) => violations.push(`${e.violatedDirective} ${e.blockedURI || "inline"} ${e.sourceFile || ""}:${e.lineNumber || 0}`);
  const onError = (e) => errors.push(String(e.message || e.reason || e));
  document.addEventListener("securitypolicyviolation", onViolation);
  window.addEventListener("error", onError);
  window.addEventListener("unhandledrejection", onError);
  await wait(2500); // let the overview load
  const tabs = {};
  for (const tab of document.querySelectorAll("[role=tab]")) {
    tab.click();
    await wait(800);
    const panel = document.querySelector(`[data-panel="${tab.dataset.tab}"]`);
    tabs[tab.dataset.tab] = panel ? !panel.hidden : false;
  }
  document.querySelector('[role=tab][data-tab="projects"]')?.click();
  const ask = document.getElementById("ask");
  const field = document.getElementById("p-add");
  let dialog = "skipped";
  if (ask && field) {
    const before = field.value;
    field.value = "/tmp/hub-csp-probe-not-a-project";
    document.getElementById("p-add-go").click();
    await wait(400);
    const opened = ask.open;
    const focus = document.activeElement?.id;
    ask.dispatchEvent(new Event("cancel", { cancelable: true }));
    await wait(300);
    field.value = before;
    dialog = opened && !ask.open && focus === "ask-no" ? "ok (opened, focus on 取消, Esc cancelled)" : `unexpected (opened=${opened}, focus=${focus}, open=${ask.open})`;
  }
  document.removeEventListener("securitypolicyviolation", onViolation);
  window.removeEventListener("error", onError);
  window.removeEventListener("unhandledrejection", onError);
  const csp = (await fetch("/", { method: "HEAD" })).headers.get("content-security-policy");
  return { violations, errors, tabs, dialog, cspHeader: csp };
})();
