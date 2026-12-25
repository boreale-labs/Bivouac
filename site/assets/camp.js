// The visitor's own camp (site/README.md, docs/interoperability.md): the homebrews
// they keep, by console, each with the version they last looked at. It stays in this
// browser; a shared one is in the address after the #, which no server is sent.
(() => {
  "use strict";
  const { page, root, home, keep, dot } = document.body.dataset;
  const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
  const KEY = "bivouac-camp";
  const SCHEMA = 1;

  // {schema, apps: {"jksv@switch": "the version last seen"}}. One written by a newer
  // site is left alone: nothing is shown of it, and nothing is written over it.
  const read = () => {
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(KEY)); } catch { /* None, or refused. */ }
    if (!kept || typeof kept !== "object") return { schema: SCHEMA, apps: {} };
    if (kept.schema !== SCHEMA) return { closed: true, apps: {} };
    return { ...kept, apps: kept.apps && typeof kept.apps === "object" ? kept.apps : {} };
  };
  const write = (camp) => {
    if (camp.closed) return false;
    try { localStorage.setItem(KEY, JSON.stringify(camp)); return true; } catch { return false; }
  };
  const change = (make) => { const camp = read(); make(camp.apps); return write(camp); };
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
    if (keys.some((key) => has(key) && read().apps[key] !== now[key])) change((apps) => { for (const key of keys) if (key in apps) apps[key] = now[key]; });
  }

  // ---- What came out since: a dot in the menu, a line on the home page.
  let versions = null;
  const latest = async () => {
    versions ??= fetch(`${root}api/1/versions.json`).then((answer) => (answer.ok ? answer.json() : {})).then((found) => (found.schema === 1 ? found.versions : {})).catch(() => ({}));
    return versions;
  };
  async function signal() {
    const { apps } = read();
    const keys = Object.keys(apps);
    const now = keys.length ? await latest() : {};
    const fresh = keys.filter((key) => now[key] && now[key] !== apps[key]).length;
    for (const link of all(".nav-camp, .nav-button")) link.querySelector(".camp-dot")?.remove();
    if (fresh) {
      for (const link of all(".nav-camp, .nav-button")) {
        const mark = element("i", "camp-dot");
        if (link.matches(".nav-camp")) mark.append(element("span", "sr", count(dot, fresh)));
        link.append(mark);
      }
    }
    const mine = document.querySelector("#mine");
    if (!mine) return;
    const known = keys.filter((key) => now[key]);
    mine.hidden = !known.length;
    mine.querySelector(".mine-tents").replaceChildren(...known.slice(0, 7).map((key) => tent(now[key] === apps[key] ? "lit" : "lit fresh")));
    mine.querySelector(".mine-said").textContent = fresh ? count(dot, fresh) : count(mine.dataset.words, known.length);
  }
  if (usable) signal();
  // For the page that reads a card (card.js): {key: version} to pitch at once, and the versions, asked for beforehand.
  window.camp = { usable, ready: latest, take: (found) => { const kept = change((apps) => Object.assign(apps, found)); refresh(); signal(); return kept; }, has };

  // ---- The news: a console, or the camp's alone, and the latest first.
  const news = document.querySelector(".news-filters");
  if (news) {
    news.querySelector(".only").hidden = !usable;
    const more = document.querySelector(".more-of");
    let most = 15;
    const show = () => {
      let shown = 0;
      const chosen = news.elements.console.value;
      const { apps } = read();
      const mine = news.elements.mine.checked;
      for (const day of all(".day")) {
        // A day is never cut in two.
        const late = shown >= most;
        for (const row of all(".app", day)) {
          const consoles = row.dataset.consoles.split(" ");
          const { id } = row.dataset;
          row.hidden = (chosen && !consoles.includes(chosen)) || (mine && !consoles.some((name) => Object.hasOwn(apps, `${id}@${name}`)));
        }
        const inside = all(".app:not([hidden])", day).length;
        shown += inside;
        day.hidden = late || !inside;
      }
      more.hidden = shown <= all(".day:not([hidden]) .app:not([hidden])").length;
      document.querySelector(".news-none").hidden = Boolean(document.querySelector(".day:not([hidden])"));
    };
    news.classList.add("ready");
    news.addEventListener("change", () => { most = 15; show(); });
    more.addEventListener("click", () => {
      const last = all(".day:not([hidden])").at(-1);
      most = Infinity;
      show();
      last.nextElementSibling?.querySelector(".app:not([hidden]) a")?.focus();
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
  const shared = () => {
    const keys = [];
    for (const [console, names] of new URLSearchParams(location.hash.slice(1))) {
      for (const name of names.split(",")) if (rows.has(`${name}@${console}`)) keys.push(`${name}@${console}`);
    }
    return keys;
  };
  const address = () => {
    const consoles = {};
    for (const key of Object.keys(read().apps).filter((one) => rows.has(one))) {
      const [name, console] = key.split("@");
      (consoles[console] ??= []).push(name);
    }
    const url = new URL(location.href);
    url.hash = Object.entries(consoles).map(([console, names]) => `${console}=${names.join(",")}`).join("&");
    url.search = "";
    return url.href;
  };

  const line = (key, why, visiting) => {
    const app = rows.get(key);
    const row = app.make("h3");
    const { apps } = read();
    const said = element("div", "camp-line");
    for (const one of why) said.append(element("p", "camp-why", one));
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
      if (apps[key] !== version) press(words.camp_seen, (kept) => { kept[key] = version; });
      press(words.camp_out, (kept) => { delete kept[key]; });
      said.append(tools);
    }
    row.append(said);
    return row;
  };

  function draw() {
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
    const attention = keys.filter((key) => reasons(key).length || rows.get(key).danger || rows.get(key).state === "risk").sort((a, b) => grave(b) - grave(a));
    const fresh = visiting ? [] : keys.filter((key) => apps[key] !== rows.get(key).version && !attention.includes(key));
    const rest = keys.filter((key) => !attention.includes(key) && !fresh.includes(key));
    const why = (key) => [...(visiting || apps[key] === rows.get(key).version ? [] : [words.camp_new_for.replace("{version}", () => rows.get(key).version)]), ...reasons(key)];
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
    box.pitch.hidden = visiting || !usable;
    box.carry.hidden = visiting || !keys.length;
    ground.querySelector(".shared-only").hidden = !visiting;
    ground.querySelector('[data-do="take"]').hidden = !usable;
    document.querySelector("#camp-title").textContent = visiting ? words.camp_shared_title : title;
    document.querySelector("#camp-lede").textContent = visiting ? words.camp_shared_text : lede;
    for (const button of all(".pick-one")) button.setAttribute("aria-pressed", String(Object.hasOwn(apps, button.dataset.key)));
  }
  const title = document.querySelector("#camp-title").textContent;
  const lede = document.querySelector("#camp-lede").textContent;

  // A console's homebrews come when they are asked for: those of the camp, then those to choose from.
  const loaded = new Map();
  const load = (console) => {
    if (!loaded.has(console)) {
      loaded.set(console, window.once.rows(console).then((apps) => { for (const app of apps) rows.set(app.key, app); return apps; }));
      loaded.get(console).catch(() => loaded.delete(console));
    }
    return loaded.get(console);
  };
  const there = all('[name="camp-console"]').map((one) => one.value);
  const needed = () => {
    const wanted = new Set([...Object.keys(read().apps).map((key) => key.split("@")[1]), ...new URLSearchParams(location.hash.slice(1)).keys()]);
    return Promise.all(there.filter((name) => wanted.has(name)).map(load));
  };
  async function start() {
    const again = () => needed().then(draw).catch(closed);
    addEventListener("hashchange", again);
    addEventListener("storage", (event) => { if (event.key === KEY) again(); });
    await needed();
    draw();
    await choose();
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
    "seen-all": () => { change((apps) => { for (const key of Object.keys(apps)) if (rows.has(key)) apps[key] = rows.get(key).version; }); draw(); signal(); },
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
