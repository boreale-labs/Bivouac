// "Works for me" on a sheet (site/README.md): the answers, read from the branch `works` when the sheet is
// looked at, counted by console. It counts and never concludes. What is counted comes first and has nothing
// of the page, so that the tests run it (tests/test_works.py).
(() => {
  "use strict";
  const RESULTS = ["works", "partly", "fails"];
  const same = (version) => String(version).trim().toLowerCase().replace(/^v\.? ?(?=\d)/, "");

  // {now: [{console, reports}], before: [{console, version, reports}], total, older}, newest first.
  const count = (reports, app) => {
    const here = new Map(app.consoles.map((console) => [console.id, console]));
    const now = new Map(), before = new Map();
    for (const one of [...(Array.isArray(reports) ? reports : [])].sort((a, b) => String(b.at).localeCompare(String(a.at)))) {
      const console = here.get(one.console);
      if (!console || !RESULTS.includes(one.result)) continue;
      const today = console.versions.some((version) => same(version) === same(one.version));
      const [found, key] = today ? [now, one.console] : [before, `${one.console} ${same(one.version)}`];
      if (!found.has(key)) found.set(key, { console, version: one.version, reports: [] });
      found.get(key).reports.push(one);
    }
    const order = app.consoles.map((console) => console.id);
    const sorted = [...now.values()].sort((a, b) => order.indexOf(a.console.id) - order.indexOf(b.console.id));
    const sum = (groups) => groups.reduce((total, group) => total + group.reports.length, 0);
    return { now: sorted, before: [...before.values()], total: sum(sorted), older: sum([...before.values()]) };
  };
  globalThis.works = { count, RESULTS };
  if (typeof document === "undefined") return;

  const SHOWN = 6, OLDER = 8;
  const MARKS = { works: "M3.5 8.5l3 3 6-7", partly: "M8 3.5v5.5M8 12.2v.3", fails: "M4 4l8 8M12 4l-8 8" };
  const make = (tag, name, ...inside) => {
    const one = document.createElement(tag);
    if (name) one.className = name;
    one.append(...inside.filter((child) => child !== null && child !== ""));
    return one;
  };
  const draw = (name, attributes, ...inside) => {
    const one = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [key, value] of Object.entries(attributes)) one.setAttribute(key, value);
    one.append(...inside);
    return one;
  };
  const mark = (result) => draw("svg", { class: `wk-mark wk-${result}`, viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" }, draw("path", { d: MARKS[result] }));
  // Only GitHub is ever linked.
  const way = (address, name, inside) => {
    const one = make(address.startsWith("https://github.com/") ? "a" : "span", name, inside);
    if (one.tagName === "A") one.href = address;
    return one;
  };

  const show = (part, app, reports) => {
    const lang = document.documentElement.lang || "en";
    const words = Object.fromEntries([...part.querySelector(".wk-words").content.querySelectorAll("[data-w]")].map((one) => [one.dataset.w, one.textContent]));
    const number = (value) => value.toLocaleString(lang);
    const filled = (key, value) => words[key].replace(/\{(n|version)\}/, () => value);
    const { now, before, total, older } = count(reports, app);
    const tally = (group) => make("ul", "wk-tally", ...RESULTS.map((result) => {
      const many = group.filter((one) => one.result === result).length;
      return make("li", many ? "wk-row" : "wk-row wk-zero", mark(result), make("span", "wk-said", words[result]), make("b", "", number(many)),
        draw("svg", { class: "wk-bar", viewBox: "0 0 100 6", preserveAspectRatio: "none", "aria-hidden": "true", focusable: "false" },
          draw("rect", { class: "wk-track", width: "100", height: "6" }), draw("rect", { class: `wk-${result}`, width: String(Math.round((100 * many) / group.length)), height: "6" })));
    }));
    const head = (console, version) => make("p", "wk-console", make("b", "", console.name), make("span", "", filled("version", version)));
    const line = (one) => {
      const written = new Date(one.at);
      const when = make("time", "", Number.isNaN(written.getTime()) ? "" : written.toLocaleDateString(lang, { dateStyle: "medium" }));
      when.dateTime = String(one.at).slice(0, 10);
      const console = app.consoles.find((known) => known.id === one.console);
      const what = [console.name, filled("version", one.version), one.firmware ? filled("system", one.firmware) : ""].filter(Boolean).join(" · ");
      return make("li", "", mark(one.result), make("div", "",
        make("p", "", way(String(one.url), "talk-name", one.author), String(one.author).toLowerCase() === app.owner ? make("span", "talk-badge", words.author) : null, make("span", "wk-said", words[one.result])),
        make("p", "wk-what", `${what} · `, when)));
    };
    const found = [];
    if (total) {
      found.push(make("ul", "wk-cards", ...now.map(({ console, reports: group }) => make("li", "wk-card", head(console, console.versions.join(", ")),
        make("p", "wk-count", filled("count", number(group.length))), tally(group), group.length === 1 ? make("p", "wk-one", words.one) : null))));
      const latest = now.flatMap((group) => group.reports).sort((a, b) => String(b.at).localeCompare(String(a.at))).slice(0, SHOWN);
      found.push(make("ul", "wk-lines", ...latest.map(line)));
    } else {
      found.push(make("div", "talk-none", part.querySelector(".wk-art").content.cloneNode(true), make("p", "", words.empty)));
    }
    if (older) {
      found.push(make("details", "talk-earlier", make("summary", "", filled("others", number(older))),
        make("ul", "wk-cards", ...before.slice(0, OLDER).map(({ console, version, reports: group }) => make("li", "wk-card", head(console, version), tally(group))))));
    }
    part.querySelector(".wk-found").replaceChildren(...found);
  };

  const read = async (part) => {
    const app = JSON.parse(part.dataset.app);
    try {
      const answer = await fetch(part.dataset.answers, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
      if (!answer.ok) return;
      const file = await answer.json();
      // Nowhere to answer yet, or a file of another shape: the sheet stays as if there were no such part.
      if (file.schema !== 1 || !file.open) return;
      show(part, app, file.sheets[app.id]);
      part.hidden = false;
      if (location.hash === "#works") {
        for (let one = part.closest("details"); one; one = one.parentElement.closest("details")) one.open = true;
        part.scrollIntoView();
      }
    } catch { /* Out of reach: the same. */ }
  };
  // The part comes with the rest of the sheet (sheet.js), which says so before putting it in the page.
  document.addEventListener("rows", (event) => {
    const part = event.detail.querySelector?.("#works");
    if (part) read(part);
  });
})();
