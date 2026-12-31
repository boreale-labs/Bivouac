// The page that puts two or three homebrews of a console side by side (site/README.md, "Comparing"). compare-facts.js
// says what is compared; this asks for the facts, api/1/app/<id>.json as any other program would, and shows them. What is
// compared is in the address after the #: it can be shared, and neither a server nor the audience counter gets it from there.
import { MOST, address, apart, asked, between, facts } from "./compare-facts.js";

const { root, home, sheets, lang, assets } = document.body.dataset;
const one = (selector, inside = document) => inside.querySelector(selector);
const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
const element = (name, css = "", ...inside) => { const made = Object.assign(document.createElement(name), css && { className: css }); made.append(...inside.filter((part) => part !== null)); return made; };

const box = one("#compared");
const words = JSON.parse(box.dataset.words);
const consoles = JSON.parse(box.dataset.consoles);
const marked = box.dataset.marked.split(" ");
const language = box.dataset.texts;
const parts = Object.fromEntries(["brief", "facts", "choose"].map((name) => [name, one(`#${name}`)]));
const press = Object.fromEntries(all("[data-do]").map((button) => [button.dataset.do, button]));
const said = one(".compare-said", box);
const drawing = (name) => one(`[data-drawn="${name}"]`, one("#drawn").content).firstElementChild.cloneNode(true);

let chosen = { console: "", ids: [] };
let whole = false;                  // The facts that are the same for all are shown too.
let choosing = false;

// ---- The facts, each file asked for once.
const kept = new Map();
const read = (path) => {
  if (!kept.has(path)) {
    kept.set(path, fetch(path).then(async (answer) => {
      if (answer.status === 404) return null;
      const found = answer.ok ? await answer.json() : {};
      if (found.schema !== 1) throw new Error(`${path} is not of schema 1`);
      return found;
    }));
    kept.get(path).catch(() => kept.delete(path));
  }
  return kept.get(path);
};
const spare = (path) => read(path).catch(() => null);          // What the page can do without.
let writing = null;                 // How the language writes a day, a number and a size (once.js).
const tell = (sign, value) => window.once.told(`\u0091${sign}${value}\u0094`, writing);
let names = new Map();              // Of the homebrews that one needs.

const load = async ({ console, ids }) => {
  const [own, numbers, ...apps] = await Promise.all([read(`${home}words.json`), spare(`${root}api/1/stats.json`), ...ids.map((id) => read(`${root}api/1/app/${id}.json`))]);
  const texts = (language ? await spare(`${root}api/1/text/${language}/sheets-${console}.json`) : null)?.texts ?? {};     // One file for the console.
  writing = own;
  const found = apps.map((app, at) => app && { ...facts(app, console, marked.includes(console), numbers?.apps[ids[at]]?.downloads ?? null), texts });
  if (found.some((app) => app?.needs?.flat().some((need) => need.id && !names.has(need.id)))) {
    names = new Map(Object.values((await spare(`${root}apps/repositories.json`))?.apps ?? {}));
  }
  return found.filter((app) => app?.id);
};

// ---- Words. A text of a sheet is in the page's language, or in English and marked so.
const own = (app, english) => {
  const found = language ? app.texts[english] : english;
  const text = element("span", "", found ?? english);
  if (!found) text.lang = "en";
  return text;
};
const unsure = (text = words.cmp_unknown) => element("span", "unsure", drawing("sign-unknown"), element("span", "", text));
const deep = () => element("span", "deep", drawing("deep"), words.deep_mark);
const levelOf = (app) => (app.level === null ? unsure() : element("span", app.grade ? "level" : "level unrated", drawing(`crests-${app.grade}`), words[`grade_${app.grade}`]));
const answer = (status) => element("span", `answer-sign ${status}`, drawing(`sign-${status}`), words[`qual_${status}`]);
// A rule that is not followed, or not known, is said in its own words: the line's name with a cross would read as a yes.
const rule = (app, name) => {
  const status = app.status(name);
  const said = { missing: "no", unknown: "unknown" }[status];
  if (!said) return answer(status);
  const key = `rule_${said}_${name}`;
  return element("span", `answer-sign ${status}`, drawing(`sign-${status}`), (app.several && words[`${key}_many`]) || words[key]);
};
const system = (state) => element("span", `state ${state}`, element("i"), words[`state_${state}`]);
const list = (items, css) => element("ul", css, ...items.map((item) => element("li", "", item)));
const sheet = (id, name, css = "") => { const link = element("a", css, name); link.href = `${sheets}app/${id}/`; return link; };
const stack = (...lines) => { const group = document.createDocumentFragment(); group.append(...lines.filter(Boolean).map((line) => element("p", "", line))); return group; };
const joined = (items, between_) => items.flatMap((item, at) => (at ? [between_, item] : [item]));
const tile = (app) => {
  if (!app.icon) {
    // The frame the pages draw for it (tile() in site_parts.py).
    const none = element("span", `tile standin c-${app.category}`);
    none.ariaHidden = "true";
    none.dataset.initial = [...app.name][0].toUpperCase();
    return none;
  }
  const picture = Object.assign(new Image(56, 56), { className: "tile logo", alt: "", decoding: "async", src: assets + app.icon });
  return picture;
};
const spoken = (code) => {
  let name = code;
  try { name = new Intl.DisplayNames([code], { type: "language" }).of(code) ?? code; } catch { /* A code this browser does not know. */ }
  const text = element("span", "", name);
  text.lang = code;
  return text;
};

// ---- The lines of the table. `long`: words that a third of a phone is too narrow for. `same` is what two homebrews must share for the line to say nothing; without it, it is always shown.
const need = (any) => element("span", "", ...joined(any.map(({ id, name }) => (id && names.has(id) ? sheet(id, names.get(id)) : name ?? names.get(id) ?? id)), ` ${words.rel_or} `));
const range = ({ min, max }) => words.fw_short.replace("{range}", () => (min && max ? `${min} – ${max}` : min ? `≥\u00a0${min}` : `≤\u00a0${max}`));
const licence = (app) => (!app.licence ? words.licence_none : app.licence === "other" ? words.licence_other : app.licence);
const lines = (own_) => [
  [words.questions_title, [
    { name: words.chg_title, long: true, cell: (app) => { const said = !app.changes ? unsure(words.chg_unread) : app.changes.length ? list(app.changes.filter((what) => words[`chg_${what}`]).map((what) => words[`chg_${what}`])) : words.chg_none; return app.deep ? element("div", "", deep(), typeof said === "string" ? element("p", "", said) : said) : said; } },
    { name: words.cmp_risks, long: true, note: (apps) => apps.some((app) => app.risks && !app.risks.length) && words.cmp_no_risk,
      cell: (app) => (!app.risks ? unsure() : app.risks.length ? list(app.risks.map((risk) => own(app, risk.what)), "risk-list") : words.flt_none) },
  ]],
  [words.qual_title, [
    { name: words.qual_word, cell: (app) => stack(levelOf(app), app.grade && element("small", "", words.grade_of.replace("{n}", app.grade)), app.open && element("small", "", words.cmp_open)) },
    ...["fingerprint", "built", "guarded", "stable", "reports", "notes"].map((id) => ({ name: words[`rule_q_${id}`], long: true, same: (app) => app.status(id), cell: (app) => rule(app, id) })),
  ]],
  [words.area_upkeep, [
    { name: words.upkeep, cell: (app) => ({ active: () => words.cmp_active, finished: () => words.cmp_finished, archived: () => stack(element("span", "left", element("i"), words.rel_left), words.upkeep_archived),
      unmaintained: () => element("span", "left", element("i"), words.rel_left) }[app.state] ?? unsure)() },
    { name: words.sort_date, same: (app) => app.date + app.version, cell: (app) => stack(element("b", "", app.version, ...(app.early ? [" ", element("em", "", words.early)] : [])), tell("@", app.date)) },
    { name: words.cmp_changed, same: (app) => app.changed, cell: (app) => (app.changed ? tell("@", app.changed) : unsure()) },
    { name: words.cmp_answered, same: (app) => app.answers && `${app.answers.given}/${app.answers.asked}`, cell: (app) => (!app.answers ? unsure() : app.answers.asked ? `${app.answers.given} / ${app.answers.asked}` : words.cmp_none_asked) },
  ]],
  [words.area_compatibility, [
    own_ ? { name: words.cmp_system, cell: (app) => (app.system ? system(app.system) : unsure(words.state_unknown)) }
      : { name: words.kind_title, long: true, same: (app) => app.kind, cell: (app) => (app.kind && words[`kind_${app.kind}`]) || unsure() },
    { name: words.fw_title, same: (app) => app.firmware && range(app.firmware), cell: (app) => (app.firmware ? range(app.firmware) : unsure(words.fw_none)) },
    { name: words.rel_needs, long: true, same: (app) => JSON.stringify([app.needs.map((any) => any.map(({ id, name }) => id ?? name)), app.wants]),
      cell: (app) => (app.needs.length ? list(app.needs.map(need)) : app.wants ? own(app, app.wants) : words.cmp_unsaid) },
    ...(own_ ? [{ name: words.cmp_behind, same: (app) => app.background, cell: (app) => (!app.background ? unsure() : app.background === "none" ? words.cmp_no : words[`s_${app.background}`]) }] : []),
  ]],
  [words.cmp_download, [
    { name: words.cmp_file, cell: (app) => (app.size === null ? unsure() : tell("%", app.size)) },
    { name: words.cmp_unpacked, same: (app) => app.unpacked, cell: (app) => (app.unpacked === null ? unsure() : tell("%", app.unpacked)) },
  ]],
  [words.s_does, [
    { name: words.s_does, long: true, cell: (app) => (app.features ? list(app.features.map((feature) => own(app, feature)), "does-list") : stack(own(app, app.summary), unsure(words.cmp_no_features))) },
    { name: words.s_languages, long: true, same: (app) => app.languages?.join(), cell: (app) => (app.languages ? element("span", "", ...joined(app.languages.map(spoken), ", ")) : unsure()) },
    { name: words.s_downloads, same: (app) => app.downloads, cell: (app) => (app.downloads === null ? unsure() : tell("#", app.downloads)) },
    { name: words.licence, same: (app) => app.licence, cell: licence },
  ]],
];

// ---- What is shown.
const peak = () => {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const path = document.createElementNS(svg.namespaceURI, "path");
  for (const [name, value] of [["viewBox", "0 0 200 100"], ["preserveAspectRatio", "none"], ["aria-hidden", "true"], ["class", "height"]]) svg.setAttribute(name, value);
  path.setAttribute("d", "M0 100L38 60L56 67L100 0L136 52L152 46L200 100Z");
  svg.append(path);
  return svg;
};
// Each stands at the height of its level.
const column = (app) => {
  const item = element("li", `at-${app.level ?? 0}`);
  const out = element("button", "out", "×");
  out.type = "button";
  out.setAttribute("aria-label", `${words.camp_out}: ${app.name}`);
  out.addEventListener("click", () => { set({ ...chosen, ids: chosen.ids.filter((id) => id !== app.id) }); (one(".heights .out") ?? one("h2", parts.choose)).focus(); });
  item.append(element("div", "stands", tile(app), peak()), element("div", "who-is", sheet(app.id, app.name), levelOf(app), ...(app.deep ? [deep()] : [])), out);
  return item;
};

const brief = (apps) => {
  const found = apart(apps);
  const names_ = { reach: words.cmp_least_reach, level: words.sort_level, upkeep: words.cmp_active, system: words.state_up, size: words.cmp_smallest };
  const value = { level: levelOf, size: (app) => tell("%", app.size) };
  one(".rows", parts.brief).replaceChildren(...found.map(({ key, best, unknown }) => {
    const told = element("dd", "", element("ul", "ahead", ...best.map((app) => element("li", "", tile(app), element("strong", "", app.name), value[key] ? element("span", "", value[key](app)) : null))));
    if (unknown.length) told.append(unsure(words.cmp_unsure.replace("{names}", () => unknown.map(({ name }) => name).join(", "))));
    return element("div", "", element("dt", "", names_[key]), told);
  }));
  if (!found.length) one(".rows", parts.brief).append(element("div", "", element("dt", "", words.cmp_nothing)));
};

const role = (name, made) => { made.setAttribute("role", name); return made; };
const table = (apps) => {
  const head = (inside, scope, css) => { const cell = role(scope === "col" ? "columnheader" : "rowheader", element("th", css, ...inside)); cell.scope = scope; return cell; };
  const top = role("rowgroup", element("thead", "", role("row", element("tr", "", role("cell", element("td")), ...apps.map((app) => head([tile(app), element("span", "", app.name)], "col"))))));
  let hidden = 0;
  const bodies = lines(marked.includes(chosen.console)).map(([title, rows]) => {
    const group = element("tr", "group", Object.assign(head([title], "rowgroup"), { colSpan: apps.length + 1 }));
    const body = role("rowgroup", element("tbody", "", role("row", group), ...rows.map(({ name, long, note, same, cell }) => {
      // A line named as its group is: said once to the eye.
      const line = role("row", element("tr", long ? "long" : "", head([name === title ? element("span", "sr", name) : name, note?.(apps) ? element("small", "", note(apps)) : null], "row")));
      for (const app of apps) line.append(role("cell", element("td", "", Object.assign(element("span", "whose", app.name), { ariaHidden: "true" }), element("div", "", cell(app)))));
      if (same && new Set(apps.map((app) => same(app) ?? null)).size === 1) { line.classList.add("alike"); hidden += 1; }
      return line;
    })));
    return body;
  });
  const versus = one(".versus");
  versus.className = `versus of-${apps.length}`;
  versus.setAttribute("aria-label", words.cmp_title);
  const ways = element("tr", "ways", role("cell", element("td")), ...apps.map((app) => {
    const way = sheet(app.id, words.own_see, "button");
    way.setAttribute("aria-label", `${words.own_see}: ${app.name}`);
    return role("cell", element("td", "", Object.assign(element("span", "whose", app.name), { ariaHidden: "true" }), way));
  }));
  versus.replaceChildren(top, ...bodies, role("rowgroup", element("tfoot", "", role("row", ways))));
  press.whole.textContent = words.cmp_whole.replace("{n}", hidden);
  press.whole.parentElement.hidden = !hidden;
  versus.classList.toggle("whole", whole);
};

const notes = (apps) => {
  const say = { clash: ({ one: a, other }) => [element("strong", "", a.name), ". ", words.camp_clash.replace("{names}", () => other.name)],
    apart: ({ one: a, other }) => [element("strong", "", a.name), ". ", `${words.rel_conflicts}${words.colon}${other.name}`], after: ({ one: a, other }) => [element("strong", "", a.name), ". ", words.camp_after.replace("{name}", () => other.name)] };
  one(".between").replaceChildren(...between(apps).map((link) => element("li", link.kind === "after" ? "" : "risky", ...(link.kind === "after" ? [] : [drawing("note")]), element("p", "", ...say[link.kind](link)))));
};

let turn = 0;
async function draw() {
  const mine = ++turn;
  let apps = [];
  let failed = false;
  try { apps = chosen.ids.length ? await load(chosen) : []; } catch { failed = true; }
  if (mine !== turn) return;
  // What the address names and Bivouac does not have for this console is said, not passed over.
  const gone = failed ? [] : chosen.ids.filter((id) => !apps.some((app) => app.id === id));
  chosen = { console: chosen.console, ids: failed ? chosen.ids : apps.map(({ id }) => id) };
  box.hidden = !apps.length && !gone.length && !failed;
  said.textContent = failed ? words.card_failed : gone.length ? words.cmp_missing.replace("{console}", consoles[chosen.console]).replace("{names}", () => gone.join(", ")) : "";
  const heights = one(".heights", box);
  heights.hidden = !apps.length;
  one("ul", heights).className = `of-${apps.length}`;
  one("ul", heights).replaceChildren(...apps.map(column));
  notes(apps);
  const enough = apps.length > 1;
  parts.brief.hidden = parts.facts.hidden = press.share.hidden = !enough;
  if (enough) { brief(apps); table(apps); }
  press.add.hidden = failed || !enough || apps.length >= MOST || choosing;
  parts.choose.hidden = failed || apps.length >= MOST || (enough && !choosing);
  if (!parts.choose.hidden) await offer(apps);
}
const set = (next, push = true) => {
  chosen = { console: next.ids.length ? next.console : "", ids: next.ids };
  if (push) history.replaceState(history.state, "", `${location.pathname}${location.search}${address(chosen.console, chosen.ids)}`);
  return draw();
};

// ---- The choice of one more: those like it first, or a console's most downloaded, or the words looked for.
const SOME = 24;
const find = one("#compare-find");
const picks = all('[name="compare-console"]');
const none = one(".pick-none", parts.choose);
const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
let offered = 0;
async function offer(apps) {
  const mine = ++offered;
  if (chosen.console) for (const pick of picks) pick.checked = pick.value === chosen.console;
  // One console at a time: it is chosen with the first.
  const line = one(".devices", parts.choose);
  line.hidden = apps.length > 0;
  window.deviceInSight(one(".devices-row", line));
  const console = picks.find((pick) => pick.checked).value;
  const wanted = plain(find.value).split(/\s+/).filter(Boolean);
  try {
    const rows = (await window.once.rows(console)).filter((row) => !chosen.ids.includes(row.id));
    const telling = wanted.length ? await window.once.found() : null;
    if (mine !== offered) return;
    const known = new Map(rows.map((row) => [row.id, row]));
    const like = [...new Set(apps.flatMap((app) => (app.links.similar ?? []).map(({ id }) => id)))].filter((id) => known.has(id)).map((id) => known.get(id));
    const many = [...rows].sort((a, b) => (b.downloads ?? 0) - (a.downloads ?? 0));
    const starts = (row) => plain(row.name).startsWith(wanted[0]);
    const shown = wanted.length ? many.filter((row) => wanted.every((word) => plain(telling(row)).includes(word))).sort((a, b) => starts(b) - starts(a)) : like.length ? like : many;
    one(".like", parts.choose).hidden = Boolean(wanted.length) || !like.length;
    one(".pick-all", parts.choose).replaceChildren(...shown.slice(0, SOME).map((row) => {
      const button = element("button", "pick-one", row.picture(), element("span", "", row.name));
      button.type = "button";
      button.addEventListener("click", async () => {
        choosing = false;
        find.value = "";
        await set({ console, ids: [...chosen.ids, row.id].slice(0, MOST) });
        if (chosen.ids.length > 1) window.borealeCount?.("compare", `${console}=${chosen.ids.join(",")}`);
        const to = chosen.ids.length > 1 ? box : one("h2", parts.choose);
        to.scrollIntoView({ block: "start" });
        (chosen.ids.length > 1 ? all(".heights .who-is a").at(-1) : to)?.focus({ preventScroll: true });
      });
      return element("li", "", button);
    }));
    none.textContent = shown.length ? "" : words.none_title;
    find.dataset.audienceFound = shown.length;
  } catch {
    if (mine === offered) none.textContent = words.card_failed;
  }
}
let drawn = [];
const again = async () => { drawn = chosen.ids.length ? await load(chosen).catch(() => []) : []; return offer(drawn); };
find.addEventListener("input", again);
for (const pick of picks) pick.addEventListener("change", again);
try { const last = localStorage.getItem("bivouac-console"); for (const pick of picks) pick.checked = last in consoles ? pick.value === last : pick.checked; } catch { /* None kept. */ }

press.add.addEventListener("click", async () => { choosing = true; await draw(); one("h2", parts.choose).scrollIntoView({ block: "start" }); one("h2", parts.choose).focus({ preventScroll: true }); });
press.whole.addEventListener("click", () => {
  whole = !whole;
  press.whole.setAttribute("aria-expanded", String(whole));
  one(".versus").classList.toggle("whole", whole);
});
press.share.addEventListener("click", async () => {
  const label = press.share.textContent;
  window.borealeCount?.("share", "compare");
  try {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) { await navigator.share({ title: document.title, url: location.href }); return; }
    await navigator.clipboard.writeText(location.href);
    press.share.textContent = words.copied;
    setTimeout(() => { press.share.textContent = label; }, 1800);
  } catch (error) {
    if (error.name !== "AbortError") said.replaceChildren(element("code", "", location.href));
  }
});
const open = () => { choosing = false; return set(asked(location.hash, Object.keys(consoles)), false); };
addEventListener("hashchange", open);
open();
