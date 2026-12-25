// On a console's list, the choice of two or three homebrews to compare (compare.js shows them). Behind a button: a list
// is first read. Then each row is one to press, whatever the filters show, and the bar at the bottom of the screen leads on.
(() => {
  "use strict";
  const bar = document.querySelector(".chosen-bar");
  const start = document.querySelector(".choose-start");
  const filters = document.querySelector(".filters");
  const list = document.querySelector(".apps");
  const MOST = 3;
  const chosen = new Map();
  let on = false;
  const count = bar.querySelector(".chosen-count");
  const names = bar.querySelector(".chosen-names");
  const go = bar.querySelector("a");

  const paint = (row) => {
    let button = row.querySelector(".take");
    if (!button) {
      button = Object.assign(document.createElement("button"), { type: "button", className: "take" });
      const name = row.querySelector(".app-what a").textContent;
      button.setAttribute("aria-label", bar.dataset.row.replace("{name}", () => name));
      button.addEventListener("click", () => {
        const { id } = row.dataset;
        if (chosen.has(id)) chosen.delete(id); else if (chosen.size < MOST) chosen.set(id, name);
        show();
      });
      row.append(button);
    }
    const taken = chosen.has(row.dataset.id);
    button.setAttribute("aria-pressed", String(taken));
    button.disabled = !taken && chosen.size >= MOST;
  };
  const show = () => {
    list.classList.toggle("choosing", on);
    bar.hidden = !on;
    start.setAttribute("aria-pressed", String(on));
    if (!on) return;
    for (const row of list.querySelectorAll(".app")) paint(row);
    const enough = chosen.size > 1;
    count.textContent = chosen.size ? bar.dataset.count.replace("{n}", chosen.size) : bar.dataset.first;
    names.textContent = [...chosen.values()].join(", ");
    go.classList.toggle("wait", !enough);
    if (enough) { go.href = `${bar.dataset.to}#${filters.dataset.console}=${[...chosen.keys()].join(",")}`; go.removeAttribute("aria-disabled"); }
    else { go.removeAttribute("href"); go.setAttribute("aria-disabled", "true"); }
  };
  const stop = () => { on = false; chosen.clear(); show(); };
  // The rows a filter brings, as they come.
  new MutationObserver(() => { if (on) for (const row of list.querySelectorAll(".app")) paint(row); }).observe(list, { childList: true });
  start.hidden = false;
  start.addEventListener("click", () => { if (on) stop(); else { on = true; show(); } });
  bar.querySelector("button").addEventListener("click", () => { stop(); start.focus(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape" && on && !document.querySelector("dialog[open]")) { stop(); start.focus(); } });
})();
