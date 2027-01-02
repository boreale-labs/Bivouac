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
      // An answer whose version is not known is counted apart, never with today's.
      const today = one.version !== "" && console.versions.some((version) => same(version) === same(one.version));
      const [found, key] = today ? [now, one.console] : [before, `${one.console} ${same(one.version)}`];
      if (!found.has(key)) found.set(key, { console, version: one.version, reports: [] });
      found.get(key).reports.push(one);
    }
    const order = app.consoles.map((console) => console.id);
    const sorted = [...now.values()].sort((a, b) => order.indexOf(a.console.id) - order.indexOf(b.console.id));
    const sum = (groups) => groups.reduce((total, group) => total + group.reports.length, 0);
    return { now: sorted, before: [...before.values()], total: sum(sorted), older: sum([...before.values()]) };
  };
  // What a console's choices offer: the homebrew's releases, today's first, and the maker's systems, newest first.
  const UNKNOWN = "unknown";
  const offered = (console, systems) => ({
    versions: [...new Set([...console.versions, ...(console.released ?? [])])].filter(Boolean),
    systems: Array.isArray(systems?.[console.id]) ? systems[console.id].filter((one) => typeof one === "string") : [],
  });
  // GitHub fills its form from the address: each field by its id (.github/DISCUSSION_TEMPLATE/).
  const address = (base, said, chosen) => {
    const fields = { console: said.consoles[chosen.console], version: chosen.version || UNKNOWN, firmware: chosen.firmware || UNKNOWN,
      tried: said.tried[chosen.tried], result: said.result[chosen.result] };
    return `${base}&${Object.entries(fields).map(([key, value]) => `${key}=${encodeURIComponent(value)}`).join("&")}`;
  };
  // Who asked to be named for this homebrew (tools/campers.py); its authors are not thanked for their own.
  const thanked = (campers, app, kind) => (Array.isArray(campers) ? campers : [])
    .filter((one) => one[kind]?.includes(app.id) && !app.authors?.includes(String(one.login).toLowerCase())).map((one) => one.login);
  globalThis.works = { count, offered, address, thanked, RESULTS };
  if (typeof document === "undefined") return;

  const SHOWN = 6, OLDER = 8;
  const byAuthor = (report, app) => Boolean(app.authors?.includes(String(report.author).toLowerCase()));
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

  // The console, version and system start at the first of their lists, the latest; how the try went is the visitor's to say.
  const choices = (part, app, systems, words) => {
    const form = part.querySelector(".wk-form");
    if (!form) return;
    const said = JSON.parse(form.dataset.said);
    const field = (key, options, required) => {
      const select = make("select", "", ...options.map(([value, name]) => {
        const option = make("option", "", name);
        option.value = value;
        return option;
      }));
      select.name = key;
      select.required = required;
      return make("label", `wk-field wk-ask-${key}`, make("span", "", words[`ask_${key}`]), select);
    };
    const console = field("console", app.consoles.map((one) => [one.id, one.name]), true);
    const picked = make("div", "wk-picked");
    const fill = () => {
      const one = app.consoles.find((known) => known.id === console.querySelector("select").value) ?? app.consoles[0];
      const { versions, systems: listed } = offered(one, systems);
      const unknown = ["", words.unknown];
      const version = field("version", [...versions.map((name) => [name, name]), unknown], false);
      const system = field("system", [...listed.map((name) => [name, name]), unknown], false);
      // A console whose maker's versions are not listed is not asked for one.
      system.hidden = listed.length === 0;
      picked.replaceChildren(version, system);
    };
    const asked = (key, names) => field(key, [["", words.choose], ...names], true);
    form.replaceChildren(console, picked,
      asked("tried", Object.keys(said.tried).map((key) => [key, words[`tried_${key}`]])),
      asked("result", RESULTS.map((key) => [key, words[key]])),
      make("button", "button primary", words.continue));
    console.querySelector("select").addEventListener("change", fill);
    fill();
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const value = (name) => form.querySelector(`[name="${name}"]`).value;
      location.assign(address(form.dataset.new, said, { console: value("console"), version: value("version"), firmware: value("system"), tried: value("tried"), result: value("result") }));
    });
  };

  const show = (part, app, reports, systems, campers) => {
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
    const versioned = (version) => (version ? filled("version", version) : words.unversioned);
    const head = (console, version) => make("p", "wk-console", make("b", "", console.name), make("span", "", versioned(version)));
    const line = (one) => {
      const written = new Date(one.at);
      const when = make("time", "", Number.isNaN(written.getTime()) ? "" : written.toLocaleDateString(lang, { dateStyle: "medium" }));
      when.dateTime = String(one.at).slice(0, 10);
      const console = app.consoles.find((known) => known.id === one.console);
      const what = [console.name, versioned(one.version), one.firmware ? filled("system", one.firmware) : ""].filter(Boolean).join(" · ");
      return make("li", "", mark(one.result), make("div", "",
        make("p", "", way(String(one.url), "wk-name", one.author), byAuthor(one, app) ? make("span", "wk-badge", words.author) : null, make("span", "wk-said", words[one.result])),
        make("p", "wk-what", `${what} · `, when)));
    };
    // An author's answer is counted with the others, and said: it is not a neutral one.
    const authored = (group) => {
      const many = group.filter((one) => byAuthor(one, app)).length;
      return many ? make("p", "wk-authored", filled("author_said", number(many))) : null;
    };
    const found = [];
    if (total) {
      found.push(make("ul", "wk-cards", ...now.map(({ console, reports: group }) => make("li", "wk-card", head(console, console.versions.join(", ")),
        make("p", "wk-count", filled("count", number(group.length))), authored(group), tally(group), group.length === 1 ? make("p", "wk-one", words.one) : null))));
      const latest = now.flatMap((group) => group.reports).sort((a, b) => String(b.at).localeCompare(String(a.at))).slice(0, SHOWN);
      found.push(make("details", "wk-all", make("summary", "", words.see), make("ul", "wk-lines", ...latest.map(line))));
    } else {
      found.push(make("div", "wk-none", part.querySelector(".wk-art").content.cloneNode(true), make("p", "", words.empty)));
    }
    if (older) {
      found.push(make("details", "wk-older", make("summary", "", filled("others", number(older))),
        make("ul", "wk-cards", ...before.slice(0, OLDER).map(({ console, version, reports: group }) => make("li", "wk-card", head(console, version), tally(group))))));
    }
    for (const [kind, key] of [["tested", "tested_by"], ["proposed", "proposed_by"]]) {
      const names = thanked(campers, app, kind);
      if (names.length) found.push(make("p", "wk-campers", make("b", "", words[key]), ...names.map((name) => way(`https://github.com/${encodeURIComponent(name)}`, "wk-name", name))));
    }
    part.querySelector(".wk-found").replaceChildren(...found);
    choices(part, app, systems, words);
  };

  const read = async (part) => {
    const app = JSON.parse(part.dataset.app);
    try {
      const answer = await fetch(part.dataset.answers, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
      if (!answer.ok) return;
      const file = await answer.json();
      // Nowhere to answer yet, or a file of another shape: the sheet stays as if there were no such part.
      if (file.schema !== 1 || !file.open) return;
      show(part, app, file.sheets[app.id], file.systems, file.campers);
      part.hidden = false;
      const asked = new URLSearchParams(location.search).get("tried");
      // A mission of "Help the camp" leads here for one console (`?tried=`): the choices open on it.
      const select = part.querySelector('[name="console"]');
      if (select && app.consoles.some((one) => one.id === asked)) {
        part.querySelector(".wk-say").open = true;
        select.value = asked;
        select.dispatchEvent(new Event("change"));
      }
      if (location.hash === "#works" || asked) {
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
