// The visitor's own camp (site/README.md, docs/interoperability.md): the homebrews
// they keep, by console, each with the version and the changes they last looked at. It stays in this
// browser; a shared one is in the address after the #, which no server is sent.
(() => {
  "use strict";
  const { page, lang, root, home, keep, dot, dotRisk, aged, again, kept } = document.body.dataset;
  const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
  const KEY = "bivouac-camp";
  const SCHEMA = 1;

  // {schema, apps: {"jksv@switch": "the version last seen"}, looked: {"jksv@switch": "the last run of the journal then"}}. One written by a newer
  // site is left alone: nothing is shown of it, and nothing is written over it.
  const read = () => {
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(KEY)); } catch { /* None, or refused. */ }
    if (!kept || typeof kept !== "object") return { schema: SCHEMA, apps: {}, looked: {} };
    if (kept.schema !== SCHEMA) return { closed: true, apps: {}, looked: {} };
    const own = (one) => (one && typeof one === "object" ? one : {});
    return { ...kept, apps: own(kept.apps), looked: own(kept.looked) };
  };
  const write = (camp) => {
    if (camp.closed) return false;
    try { localStorage.setItem(KEY, JSON.stringify(camp)); return true; } catch { return false; }
  };
  const change = (make) => {
    const camp = read();
    make(camp.apps, camp.looked);
    for (const key of Object.keys(camp.looked)) if (!Object.hasOwn(camp.apps, key)) delete camp.looked[key];
    return write(camp);
  };
  const has = (key) => Object.hasOwn(read().apps, key);
  const usable = (() => {
    if (read().closed) return false;
    try { localStorage.setItem(`${KEY}-try`, "1"); localStorage.removeItem(`${KEY}-try`); return true; } catch { return false; }
  })();
  const count = (words, number) => words.replace("{n}", number);
  const element = (name, css, text) => Object.assign(document.createElement(name), { className: css, ...(text === undefined ? {} : { textContent: text }) });

  // A name a narrow tile can cut between its words, as the sheets do: SimpleMod, then Manager.
  const named = (name) => {
    const span = element("span", "");
    for (const [at, part] of name.split(/(?<=[a-z])(?=[A-Z])/).entries()) span.append(...(at ? [document.createElement("wbr")] : []), part);
    return span;
  };

  // ---- Without internet: the copy this device keeps of the camp (offline.js, sw.js). `kept`, the day of what it
  // knows, is on a page that comes from it: such a page tells of that day only, and marks nothing as seen.
  const offline = () => import("./offline.js");
  const copied = kept ? offline().then((own) => own.read(root)).catch(() => null) : Promise.resolve(null);
  const ageing = (date, more = "", retry = location.pathname) => {
    document.querySelector(".kept")?.remove();
    const said = element("p", "");
    said.append(element("strong", "", aged.replace("{date}", new Intl.DateTimeFormat(lang, { dateStyle: "long", timeZone: "UTC" }).format(new Date(date)))));
    if (more) said.append(` ${more}`);
    // On a sheet, above its risks and its download: they are of that day.
    const who = document.querySelector(".sheet .who");
    const line = element(who ? "div" : "section", who ? "kept" : "section kept");
    line.append(element("div", "kept-in"));
    line.firstChild.append(said, Object.assign(element("a", "button small", again), { href: retry }));
    if (who) who.after(line); else document.querySelector("main").prepend(line);
  };
  if (kept && page !== "camp") ageing(kept);

  const TENT = "M1 30Q14 19 20 4Q26 19 39 30Z";
  const LIGHT = "M13.4 30Q18.4 21 20 11Q21.6 21 26.6 30Z";
  const tent = (css) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 40 30");
    svg.setAttribute("class", `tent ${css}`);
    svg.setAttribute("aria-hidden", "true");
    for (const [name, line] of [["b-tent", TENT], ["b-pole", "M19.2 0h1.6v6h-1.6z"], ["b-light", LIGHT]]) {
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.setAttribute("class", name);
      path.setAttribute("d", line);
      svg.append(path);
    }
    return svg;
  };

  // ---- On every list: a tent beside each homebrew, pitched when it is in the camp.
  const toggles = [];
  const refresh = () => { for (const paint of toggles) paint(); };
  const toggle = (button, keys, versions, paint) => {
    button.addEventListener("click", () => {
      const into = !keys.some(has);
      change((apps) => {
        if (into) apps[keys[0]] = versions[0]; else for (const key of keys) delete apps[key];
      });
      refresh();
      signal();
    });
    toggles.push(paint);
    paint();
  };
  const pitchable = (row) => {
    const { key, version } = row.dataset;
    const button = element("button", "pitch");
    button.type = "button";
    button.setAttribute("aria-label", keep.replace("{name}", () => row.querySelector("h2, h3, h4").textContent));
    button.append(tent(""));
    row.append(button);
    row.classList.add("with-pitch");
    toggle(button, [key], [version], () => button.setAttribute("aria-pressed", String(has(key))));
  };
  if (usable && page !== "camp") {
    for (const row of all(".app[data-key]")) pitchable(row);
    // Those that come after the page: a list's other rows, the rest of a sheet (once.js).
    document.addEventListener("rows", ({ detail }) => {
      for (const row of detail.matches?.(".app[data-key]") ? [detail] : all(".app[data-key]", detail)) pitchable(row);
    });
  }

  // A sheet's own button. With a file for several consoles, the console chosen last says which.
  for (const button of usable ? all(".keep") : []) {
    let keys = button.dataset.keys.split(" ");
    let versions = JSON.parse(button.dataset.versions);
    let chosen = "";
    try { chosen = localStorage.getItem("bivouac-console") || ""; } catch { /* None kept. */ }
    const first = Math.max(0, keys.findIndex((key) => key.endsWith(`@${chosen}`)));
    [keys, versions] = [keys, versions].map((list) => [list[first], ...list.filter((_, at) => at !== first)]);
    const label = button.querySelector("span");
    const add = label.textContent;
    button.hidden = false;
    toggle(button, keys, versions, () => {
      const inside = keys.some(has);
      label.textContent = inside ? button.dataset.in : add;
      button.classList.toggle("in", inside);
    });
    // Its sheet is read: its version is seen.
    const now = Object.fromEntries(keys.map((key, at) => [key, versions[at]]));
    if (!kept && keys.some((key) => has(key) && read().apps[key] !== now[key])) change((apps) => { for (const key of keys) if (key in apps) apps[key] = now[key]; });
  }

  // ---- What came out since: a dot in the menu, a line on the home page.
  let versions = null;
  const latest = async () => {
    versions ??= copied.then((copy) => copy ?? fetch(`${root}api/1/versions.json`).then((answer) => (answer.ok ? answer.json() : {})).then((found) => (found.schema === 1 ? found : {}))).then((found) => found.versions ?? {}).catch(() => ({}));
    return versions;
  };
  // And what else changed (tools/journal.py): {at, of}, the last run and each homebrew's changes, the latest first. A level
  // that moves, or one that came in, is for the page of the news.
  const TOLD = ["risk", "left", "cleared", "back"];
  let journal = null;
  const sorted = (found) => {
    const of = new Map();
    for (const one of found.changes) if (TOLD.includes(one.kind)) of.set(one.id, [...(of.get(one.id) ?? []), one]);
    return { at: found.at, of };
  };
  const changes = async () => {
    journal ??= copied.then((copy) => (copy ? { ...copy.changes, schema: 1 } : fetch(`${root}api/1/changes.json`).then((answer) => (answer.ok ? answer.json() : {}))))
      .catch(() => ({})).then((found) => (found.schema === 1 ? sorted(found) : { at: "", of: new Map() }));
    return journal;
  };
  // What a visitor has not looked at yet. A homebrew just pitched starts from today: what it is already is on its sheet.
  const unseen = ({ of }, looked, key) => (looked[key] ? of.get(key.split("@")[0]) ?? [] : []).filter(({ at }) => at > looked[key]);
  const started = ({ at }) => {
    const camp = read();
    const late = at ? Object.keys(camp.apps).filter((key) => !camp.looked[key]) : [];
    if (late.length) change((_, looked) => { for (const key of late) looked[key] = at; });
  };
  async function signal() {
    const empty = !Object.keys(read().apps).length;
    follow();
    const [now, told] = empty ? [{}, { at: "", of: new Map() }] : await Promise.all([latest(), changes()]);
    // Its sheet is read: what changed is seen, its risks are at the top.
    const here = told.at && !kept ? all(".keep").flatMap((button) => button.dataset.keys.split(" ")).filter(has) : [];
    if (here.some((key) => read().looked[key] !== told.at)) change((_, looked) => { for (const key of here) looked[key] = told.at; });
    started(told);
    const { apps, looked } = read();
    const keys = Object.keys(apps);
    const news = keys.filter((key) => now[key]).map((key) => ({ key, changed: unseen(told, looked, key) }));
    const risks = news.filter(({ changed }) => changed.some(({ kind }) => kind === "risk")).length;
    const fresh = new Set(news.filter(({ key, changed }) => now[key] !== apps[key] || changed.length).map(({ key }) => key));
    const words = risks ? count(dotRisk, risks) : count(dot, fresh.size);
    for (const link of all(".nav-camp, .nav-button")) link.querySelector(".camp-dot")?.remove();
    if (fresh.size) {
      for (const link of all(".nav-camp, .nav-button")) {
        const mark = element("i", risks ? "camp-dot risk" : "camp-dot");
        if (link.matches(".nav-camp")) mark.append(element("span", "sr", words));
        link.append(mark);
      }
    }
    const mine = document.querySelector("#mine");
    if (!mine) return;
    const known = keys.filter((key) => now[key]);
    mine.hidden = !known.length;
    mine.querySelector(".mine-tents").replaceChildren(...known.slice(0, 7).map((key) => tent(fresh.has(key) ? "lit fresh" : "lit")));
    mine.querySelector(".mine-said").textContent = fresh.size ? words : count(mine.dataset.words, known.length);
  }
  // For carry.js, which may come before or after: what the camp holds, and the day of the copy.
  const tell = (name, detail) => { window.camp[name] = detail; document.dispatchEvent(new CustomEvent(name)); };
  // The copy follows the camp: a moment after each change, and when the site knows more than it does.
  let later = 0;
  const follow = () => {
    clearTimeout(later);
    if (!usable || kept || !navigator.serviceWorker || !window.caches) return;
    const keys = Object.keys(read().apps);
    if (keys.length ? navigator.connection?.saveData && page !== "camp" : !navigator.serviceWorker.controller) return;
    later = setTimeout(async () => {
      let copy = null;
      try {
        const own = await offline();
        copy = await own.keep({ root, home, keys, link: linkOf(keys), again: page === "camp" });
        const sheet = page === "sheet" && document.querySelector(".keep")?.dataset.keys.split("@")[0];
        if (copy && sheet) await own.keepSheet(root, sheet);
        if (copy) await own.keepIcons(root);
      } catch { copy = null; /* Not kept this time: the one before, if any, stays. */ }
      tell("kept", copy?.date ?? "");
    }, 900);
  };
  const linkOf = (keys) => {
    const consoles = {};
    for (const [name, console] of keys.map((key) => key.split("@"))) (consoles[console] ??= []).push(name);
    return Object.entries(consoles).map(([console, names]) => `${console}=${names.join(",")}`).join("&");
  };
  if (usable) signal();
  // For the page that reads a card (card.js): {key: version} to pitch at once, and the versions, asked for beforehand.
  window.camp = { usable, ready: latest, take: (found) => { const kept = change((apps) => Object.assign(apps, found)); refresh(); signal(); return kept; }, has };

  // ---- The news: a console, or the camp's alone, and the latest first.
  const news = document.querySelector(".news-filters");
  if (news) {
    news.querySelector(".only").hidden = !usable;
    const more = document.querySelector(".more-of");
    let most = 15;
    const main = document.querySelector("main");
    const left = (inside) => all("[data-consoles]:not([hidden])", inside).length;
    let filtered = false;
    const show = () => {
      let shown = 0;
      const chosen = news.elements.console.value;
      const { apps } = read();
      const mine = news.elements.mine.checked;
      for (const row of all("[data-consoles]", main)) {
        const consoles = row.dataset.consoles.split(" ");
        const { id } = row.dataset;
        row.hidden = (chosen && !consoles.includes(chosen)) || (mine && !consoles.some((name) => Object.hasOwn(apps, `${id}@${name}`)));
      }
      // A choice leaves few of them: what was behind a button is shown with the rest.
      const choice = Boolean(chosen || mine);
      if (choice !== filtered) for (const more of all(".tucked", main)) more.open = choice;
      filtered = choice;
      main.classList.toggle("chosen", choice);
      for (const part of all("#risks, .arrivals, .turned", main)) part.hidden = !left(part);
      for (const title of all(".arrivals h4", main)) title.textContent = count(title.dataset.words, left(title.parentElement));
      for (const day of all(".day")) {
        // A day is never cut in two.
        const late = shown >= most;
        shown += all(".app:not([hidden])", day).length;
        day.hidden = late || !left(day);
      }
      more.hidden = !all(".day[hidden]").some(left);
      document.querySelector(".news-none").hidden = Boolean(document.querySelector(".day:not([hidden])"));
    };
    news.classList.add("ready");
    news.addEventListener("change", () => { most = 15; show(); });
    more.addEventListener("click", () => {
      const last = all(".day:not([hidden])").at(-1);
      most = Infinity;
      show();
      last.nextElementSibling?.querySelector("[data-consoles]:not([hidden]) a")?.focus();
    });
    news.addEventListener("submit", (event) => event.preventDefault());
    toggles.push(() => { if (news.elements.mine.checked) show(); });
    show();
  }

  // ---- The camp itself.
  const ground = document.querySelector("#ground");
  if (!ground) return;
  const words = JSON.parse(ground.dataset.words);
  const rows = new Map();
  const box = Object.fromEntries(["attention", "fresh", "rest", "pitch", "carry"].map((name) => [name, document.querySelector(`#${name}`)]));

  // A shared camp: #switch=jksv,sphaira&ps5=websrv. What the index does not have is left out.
  const asked = () => [...new URLSearchParams(location.hash.slice(1))].filter(([console]) => there.includes(console))
    .flatMap(([console, names]) => names.split(",").filter(Boolean).map((name) => `${name}@${console}`));
  const shared = () => asked().filter((key) => rows.has(key));
  // Without internet, those the copy does not have go along too: only the site can say that it no longer lists one.
  const address = () => {
    const url = new URL(location.href);
    url.hash = linkOf(Object.keys(read().apps).filter((one) => rows.has(one) || copy));
    url.search = "";
    return url.href;
  };

  // What changed since the visitor's last look, in words: a new risk before anything else.
  let told = { at: "", of: new Map() };
  let risks = {};
  // What the page shows, when it is not the site's own answer: the copy, and those of the camp or of the link it lacks.
  let copy = null;
  const lacking = () => (copy ? [...new Set([...Object.keys(read().apps), ...asked()])].filter((key) => !rows.has(key)).length : 0);
  const changed = (key) => unseen(told, read().looked, key);
  const since = (key) => {
    const said = { risk: ({ risk }) => words[`risk_${risk}`], left: () => words.rel_left, back: () => words.news_back, cleared: ({ risk }) => words.news_cleared.replace("{risk}", () => words[`risk_${risk}`] ?? risk) };
    return [...changed(key)].sort((a, b) => TOLD.indexOf(a.kind) - TOLD.indexOf(b.kind)).map((one) => [one.kind === "risk" ? one.risk : "", said[one.kind](one)]).filter(([, what]) => what)
      .map(([risk, what]) => ({ risk, said: words.camp_since.replace("{what}", () => what) }));
  };

  const line = (key, why, visiting) => {
    const app = rows.get(key);
    const row = app.make("h3");
    const { apps } = read();
    const said = element("div", "camp-line");
    for (const one of why) said.append(element("p", one.risk ? `camp-why danger ${one.risk}` : "camp-why", one.said ?? one));
    // What can happen, and what to do about it, on the page itself: it is there to be read without internet too.
    for (const [what, protect] of risks[app.id] ?? []) {
      const line = element("p", "camp-risk");
      line.append(window.once.made(what), " ", element("strong", "", words.risk_protect), " ", window.once.made(protect));
      said.append(line);
    }
    if (!visiting) {
      const tools = element("div", "camp-tools");
      const { name, version } = app;
      const press = (label, run) => {
        const button = element("button", "button small", label);
        button.type = "button";
        button.setAttribute("aria-label", `${label}: ${name}`);
        button.addEventListener("click", () => { change(run); draw(); signal(); });
        tools.append(button);
      };
      if (apps[key] !== version || changed(key).length) press(words.camp_seen, (kept, looked) => { kept[key] = version; if (told.at) looked[key] = told.at; });
      press(words.camp_out, (kept) => { delete kept[key]; });
      said.append(tools);
    }
    row.append(said);
    return row;
  };

  function draw() {
    // A camp that came along from the old address, and is all here already: it has done its work.
    if (new URLSearchParams(location.hash.slice(1)).has("moved") && shared().every(has)) history.replaceState(null, "", location.pathname);
    const visit = shared();
    document.querySelector("#closed").hidden = usable || visit.length > 0;
    const visiting = visit.length > 0;
    const { apps } = read();
    const keys = visiting ? visit : Object.keys(apps).filter((key) => rows.has(key));
    const inside = new Set(keys);
    const lit = (row) => !["risk", "unknown"].includes(row.state);
    const reasons = (key) => {
      const row = rows.get(key);
      const clash = (row.rivals ?? []).map((id) => `${id}@${row.console}`).filter((other) => inside.has(other)).map((other) => rows.get(other).name);
      return [...(clash.length ? [words.camp_clash.replace("{names}", () => clash.join(", "))] : []),
        ...(row.after ? [`${words.camp_after.replace("{name}", () => row.after)}${row.too ? ` ${words.rel_too_quiet}` : ""}`] : []),
        ...(row.instead ? [words.rel_camp.replace("{names}", () => row.instead)] : [])];
    };
    // The gravest first (site_parts.py, order): a brick before a crash, a crash before a pair that does not go together.
    const grave = (key) => Math.floor((rows.get(key).risk ?? 0) / 10);
    const alarming = (key) => Number(!visiting && changed(key).some(({ kind }) => kind === "risk"));
    const attention = keys.filter((key) => reasons(key).length || rows.get(key).danger || rows.get(key).state === "risk").sort((a, b) => alarming(b) - alarming(a) || grave(b) - grave(a));
    const fresh = visiting ? [] : keys.filter((key) => (apps[key] !== rows.get(key).version || changed(key).length) && !attention.includes(key));
    const rest = keys.filter((key) => !attention.includes(key) && !fresh.includes(key));
    const why = (key) => [...(visiting ? [] : since(key)), ...(visiting || apps[key] === rows.get(key).version ? [] : [words.camp_new_for.replace("{version}", () => rows.get(key).version)]), ...reasons(key)];
    for (const [name, list] of Object.entries({ attention, fresh, rest })) {
      box[name].hidden = !list.length;
      box[name].querySelector(".apps").replaceChildren(...list.map((key) => line(key, why(key), visiting)));
    }

    ground.hidden = !keys.length;
    ground.querySelector(".pitched").replaceChildren(...keys.map((key, at) => {
      const row = rows.get(key);
      const item = document.createElement("li");
      const link = element("a", "");
      link.href = `${home}app/${row.id}/`;
      link.append(tent(`${lit(row) ? "lit" : "dark"}${fresh.includes(key) ? " fresh" : ""} size-${(row.id.length + at) % 3}`), element("span", "", row.name));
      item.append(link);
      return item;
    }));
    const bright = keys.filter((key) => lit(rows.get(key))).length;
    ground.querySelector(".campsite-said").textContent = words.camp_lit_of.replace("{n}", bright).replace("{total}", keys.length);

    box.rest.querySelector(".section-head").hidden = visiting;
    box.pitch.hidden = visiting || !usable || Boolean(copy);
    box.carry.hidden = visiting || !keys.length;
    ground.querySelector(".shared-only").hidden = !visiting;
    ground.querySelector('[data-do="take"]').hidden = !usable || lacking() > 0;
    const moved = visiting && new URLSearchParams(location.hash.slice(1)).has("moved");
    document.querySelector("#camp-title").textContent = moved ? words.camp_moved_title : visiting ? words.camp_shared_title : title;
    document.querySelector("#camp-lede").textContent = moved ? words.camp_moved_text : visiting ? words.camp_shared_text : lede;
    if (copy) {
      const away = elsewhere();
      ageing(copy.date, [away && words.camp_away, lacking() && count(words.camp_kept_missing, lacking())].filter(Boolean).join(" "), away || location.href);
    }
    tell("camp", { address: address(), visiting });
    for (const button of all(".pick-one")) button.setAttribute("aria-pressed", String(Object.hasOwn(apps, button.dataset.key)));
  }
  const title = document.querySelector("#camp-title").textContent;
  const lede = document.querySelector("#camp-lede").textContent;

  // A console's homebrews come when they are asked for: those of the camp, then those to choose from.
  const loaded = new Map();
  const load = (console) => {
    if (!loaded.has(console)) {
      loaded.set(console, window.once.rows(console, copy).then((apps) => { for (const app of apps) rows.set(app.key, app); return apps; }));
      loaded.get(console).catch(() => loaded.delete(console));
    }
    return loaded.get(console);
  };
  const there = all('[name="camp-console"]').map((one) => one.value);
  const needed = () => {
    const wanted = new Set([...Object.keys(read().apps).map((key) => key.split("@")[1]), ...new URLSearchParams(location.hash.slice(1)).keys()]);
    return Promise.all(there.filter((name) => wanted.has(name)).map(load));
  };
  // The page the visitor wanted when there was no internet (sw.js): one of this site's, or none.
  const elsewhere = () => {
    const path = new URLSearchParams(location.hash.slice(1)).get("away");
    if (path === null) return "";
    const base = new URL(root, location.href).href;
    const to = new URL(`./${path}`, base).href;
    return to.startsWith(base) ? to : "";
  };
  async function start() {
    if (!kept && elsewhere()) { location.replace(elsewhere()); return; }
    const again = () => needed().then(draw).catch(closed);
    addEventListener("hashchange", again);
    addEventListener("storage", (event) => { if (event.key === KEY) again(); });
    try {
      copy = await copied;
      if (kept && !copy) throw new Error("no copy");
      [told, risks] = await Promise.all([changes(), copy ? copy.risks : window.once.risks().catch(() => ({})), needed()]);
    } catch (error) {
      // The page came, its lists did not: the copy, if there is one.
      copy = await offline().then((own) => own.read(root)).catch(() => null);
      if (!copy) throw error;
      loaded.clear();
      rows.clear();
      [told, risks] = [sorted(copy.changes), copy.risks];
      await needed();
    }
    // An icon the copy does not hold: a tent in its place.
    if (copy) for (const list of all(".apps")) list.addEventListener("error", ({ target }) => { if (target.matches("img.tile")) { const place = element("span", "tile"); place.append(tent("lit")); target.replaceWith(place); } }, true);
    started(told);
    draw();
    if (!copy) await choose();
  }

  // The tiles to press, a console at a time.
  async function choose() {
    const consoles = all('[name="camp-console"]');
    const list = document.querySelector(".pick-all");
    const find = document.querySelector("#pick-find");
    const more = list.parentElement.querySelector(".more-of");
    // Before one looks for a name: the most downloaded, and those of the camp; then all the others.
    const FIRST = matchMedia("(max-width: 37.5em)").matches ? 18 : 36;
    let whole = false;
    const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
    let tiles = [];
    const press = (app) => {
      const item = document.createElement("li");
      const button = element("button", "pick-one");
      button.type = "button";
      button.dataset.key = app.key;
      button.setAttribute("aria-pressed", String(has(app.key)));
      button.append(app.picture(), named(app.name));
      button.addEventListener("click", () => {
        // The page grows above the tiles: the one pressed stays under the finger.
        const before = button.getBoundingClientRect().top;
        change((apps) => { if (app.key in apps) delete apps[app.key]; else apps[app.key] = app.version; });
        draw();
        signal();
        scrollBy({ top: button.getBoundingClientRect().top - before, behavior: "instant" });
      });
      item.append(button);
      return { app, item };
    };
    let telling = null;
    const shelf = async () => {
      const wanted = plain(find.value).split(/\s+/).filter(Boolean);
      if (wanted.length) telling ??= await window.once.found();
      let left = 0;
      for (const [at, { app, item }] of tiles.entries()) {
        if (wanted.length) app.said ??= plain(telling(app));
        item.hidden = wanted.length ? !wanted.every((word) => app.said.includes(word)) : !whole && at >= FIRST && !has(app.key);
        if (!item.hidden) left += 1;
      }
      more.hidden = wanted.length > 0 || left === tiles.length;
      document.querySelector(".pick-none").textContent = left ? "" : words.none_title;
    };
    const open = async () => {
      const chosen = consoles.find((one) => one.checked).value;
      const apps = await load(chosen);
      if (chosen !== consoles.find((one) => one.checked).value) return;
      const byName = (a, b) => a.name.localeCompare(b.name);
      const sorted = [...apps].sort((a, b) => (b.downloads ?? 0) - (a.downloads ?? 0) || byName(a, b));
      tiles = [...sorted.slice(0, FIRST).sort(byName), ...sorted.slice(FIRST).sort(byName)].map(press);
      whole = false;
      list.setAttribute("aria-label", consoles.find((one) => one.checked).parentElement.textContent);
      list.replaceChildren(...tiles.map(({ item }) => item));
      await shelf();
    };
    find.addEventListener("input", () => shelf().catch(closed));
    more.querySelector("button").addEventListener("click", async () => {
      const next = tiles.find(({ item }) => item.hidden);
      whole = true;
      await shelf();
      next?.item.querySelector("button").focus();
    });
    let last = "";
    try { last = localStorage.getItem("bivouac-console") || ""; } catch { /* None kept. */ }
    for (const one of consoles) {
      if (one.value === last) one.checked = true;
      one.addEventListener("change", () => open().catch(closed));
    }
    await open();
  }

  const said = (button, text) => {
    const label = button.textContent;
    button.textContent = text;
    setTimeout(() => { button.textContent = label; }, 1800);
  };
  const escape = (text) => text.replace(/[&<>"]/g, (one) => `&#${one.charCodeAt(0)};`);
  const doing = {
    "seen-all": () => { change((apps, looked) => { for (const key of Object.keys(apps)) if (rows.has(key)) { apps[key] = rows.get(key).version; if (told.at) looked[key] = told.at; } }); draw(); signal(); },
    take: () => {
      const keys = shared();
      change((apps) => { for (const key of keys) apps[key] ??= rows.get(key).version; });
      history.replaceState(null, "", location.pathname);
      draw();
      signal();
    },
    mine: (event) => { event.preventDefault(); history.replaceState(null, "", location.pathname); draw(); },
    link: async ({ currentTarget }) => {
      const button = currentTarget;
      const url = address();
      try {
        if (navigator.share && matchMedia("(pointer: coarse)").matches) { await navigator.share({ title: `${title} · Bivouac`, url }); return; }
        await navigator.clipboard.writeText(url);
        said(button, words.copied);
      } catch (error) {
        if (error.name !== "AbortError") button.closest("p").replaceChildren(element("code", "", url));
      }
    },
    // The feeds of the camp, as every feed reader takes a list of them.
    opml: () => {
      const names = new Map(Object.keys(read().apps).filter((key) => rows.has(key)).map((key) => [rows.get(key).id, rows.get(key).name]));
      const base = new URL(home, location.href).href;
      const lines = [...names].map(([id, name]) => `<outline type="rss" text="${escape(name)}" xmlUrl="${base}app/${id}/feed.xml" htmlUrl="${base}app/${id}/"/>`);
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([`<?xml version="1.0" encoding="UTF-8"?>\n<opml version="2.0"><head><title>Bivouac</title></head><body>\n${lines.join("\n")}\n</body></opml>\n`], { type: "text/x-opml" }));
      link.download = "bivouac.opml";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    },
  };
  for (const button of all("[data-do]")) button.addEventListener("click", doing[button.dataset.do]);
  const closed = () => { document.querySelector("#closed").hidden = false; };
  start().catch(closed);
})();
