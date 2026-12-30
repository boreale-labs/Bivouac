// What the site writes once for every language, put in the page's (tools/once.py says how
// it is written, and does the same in told()): the rest of a sheet, the rows of a list.
window.once = (() => {
  "use strict";
  const { root, home, sheets, lang } = document.body.dataset;
  const [OPEN, OLD, NEW, CLOSE] = "\u0091\u0092\u0093\u0094";
  const INNER = new RegExp(`${OPEN}([^${OPEN}${CLOSE}]*)${CLOSE}`, "g");
  const ESCAPES = [["&", "&amp;"], ["<", "&lt;"], [">", "&gt;"]];

  const kept = new Map();
  // A file of the site, asked for once. One of another schema is as good as absent.
  const read = (address) => {
    if (!kept.has(address)) {
      kept.set(address, fetch(address).then(async (answer) => {
        const found = answer.ok ? await answer.json() : {};
        if (found.schema !== 1) throw new Error(`${address} is not of schema 1`);
        return found;
      }));
      kept.get(address).catch(() => kept.delete(address));
    }
    return kept.get(address);
  };

  // A whole number, its thousands apart as the language does.
  const number = (value, mark = document.body.dataset.thousands) => String(value).replace(/\B(?=(\d{3})+$)/g, mark);
  const told = (written, words, said = {}) => {
    const size = (value) => {
      const large = value >= 1024 * 1024;
      const amount = value / 1024 / (large ? 1024 : 1);
      return `${large && amount < 100 ? amount.toFixed(1).replace(".", words.decimal) : even(amount)}\u00a0${words.units[Number(large)]}`;
    };
    const day = (value) => {
      const [y, n, d] = value.split("-").map(Number);
      return words.day.replace(/\{([dmny])\}/g, (_, part) => ({ y, n, d, m: words.months[n - 1] ?? "" })[part]);
    };
    const signs = { "#": (value) => number(value, words.thousands), "%": size, "@": day, "&": () => words.percent, "/": () => home, ".": () => root,
      "~": (id) => said[id] ?? `<span data-late="${id}"></span>` };
    const one = (_, inside) => {
      const [what, ...swaps] = inside.split(OLD);
      let text = signs[what[0]]?.(what.slice(1)) ?? words.words[what] ?? "";
      for (const swap of swaps) {
        const [before, after] = swap.split(NEW);
        for (const [old, made] of before === "&" && !after ? ESCAPES : [[before, after]]) text = text.replaceAll(old, () => made);
      }
      return text;
    };
    let text = written;
    while (text.includes(OPEN)) text = text.replace(INNER, one);
    // A variant with no sheets of its own: those it reads (site_parts.nearest does the same to a page).
    return sheets === home ? text : text.replaceAll(`"${home}app/`, `"${sheets}app/`).replaceAll(`"${home}author/`, `"${sheets}author/`);
  };
  // As Python rounds: a half goes to the even number.
  const even = (value) => { const low = Math.floor(value); return value - low === 0.5 ? low + (low % 2) : Math.round(value); };

  const made = (html) => {
    const inside = document.createElement("template");
    inside.innerHTML = html;
    return inside.content;
  };

  // A console's homebrews: their facts, and `make`, which gives the row.
  // From `copy`, what the browser keeps of the camp (offline.js), when there is no internet.
  const rows = async (console, copy = null) => {
    const [list, words, texts] = await Promise.all([copy ? { apps: copy.lists[console] ?? [] } : read(`${root}apps/${console}/rows.json`), read(`${home}words.json`), copy ?? read(`${home}texts.json`)]);
    return list.apps.map((app) => {
      const key = `${app.id}@${console}`;
      const tell = (html) => told(html, words, texts.said);
      return { ...app, key, console, picture: () => made(tell(app.tile)),
        // `drawn`: a picture to use rather than its own, which the browser would ask the site for.
        make: (level = "h2", drawn = null) => {
          const row = Object.assign(document.createElement("li"), { className: "app" });
          Object.assign(row.dataset, { id: app.id, key, version: app.version });
          if (app.cover) row.append(made(tell(app.cover)));
          row.append(drawn ?? made(tell(app.tile)), made(tell(app.row).replaceAll("h2>", `${level}>`)));
          document.dispatchEvent(new CustomEvent("rows", { detail: row }));
          return row;
        } };
    });
  };
  // The other words a search finds a homebrew by, in the page's language.
  const found = async () => {
    const [words, texts, more] = await Promise.all([read(`${home}words.json`), read(`${home}texts.json`), read(`${home}found.json`)]);
    return (app) => [app.words, texts.said[app.id], words.words[`cat_${app.category}`], words.words[`need_${app.category}`], more.words[app.id]].join(" ");
  };
  // The search over every console (search-engine.js) and what it reads: for its window (search.js) and for a list's field (site.js).
  const here = document.currentScript.src;
  let searching = null;
  const search = () => {
    searching ??= (async () => {
      const json = async (name, again) => {
        const answer = await fetch(`${root}search/${name}.json`, { cache: again ? "reload" : "no-cache" });
        if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
        return answer.json();
      };
      const both = (again) => Promise.all([json("index", again), json(lang, again)]);
      let [engine, [facts, told]] = await Promise.all([import(new URL("search-engine.js", here)), both(false)]);
      // One of a day, the other of the day before, from the browser's cache.
      if (facts.stamp !== told.stamp) [facts, told] = await both(true);
      if (facts.schema !== 1 || told.schema !== 1 || facts.stamp !== told.stamp) throw new Error("not the same index");
      return { engine, facts, told, ready: engine.prepare(facts, told) };
    })().catch((error) => { searching = null; throw error; });
    return searching;
  };
  const said = () => read(`${home}texts.json`).then((texts) => texts.said);
  // What a homebrew's documented risks are, and how to be safe: {id: [[what, protect]]}.
  const risks = () => read(`${home}risks.json`).then((found) => found.risks);
  return { told, made, number, read, rows, found, said, risks, search };
})();
