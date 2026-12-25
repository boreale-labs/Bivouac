// The search over every console (site/README.md): from the header's button, the home
// page's field, a list with nothing to show, "/" or Ctrl+K. Its words and its index
// (search/) and the way it finds (search-engine.js) are loaded when it is first opened.
// What is looked for stays in the browser: at most in the address, after the #.
(() => {
  "use strict";
  const { root, home, lang, page } = document.body.dataset;
  const trigger = document.querySelector(".top-find");
  if (!trigger || !window.HTMLDialogElement) return;
  const STEP = 30;
  const touch = matchMedia("(hover: none) and (pointer: coarse)");
  const here = document.currentScript.src;
  const element = (name, css = "", text = undefined) => Object.assign(document.createElement(name), css ? { className: css } : {}, text === undefined ? {} : { textContent: text });
  const drawing = (code, css) => {
    const svg = new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" ${code}</svg>`, "image/svg+xml").documentElement;
    svg.setAttribute("class", css);
    svg.setAttribute("aria-hidden", "true");
    return document.importNode(svg, true);
  };
  const LENS = 'viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>';
  const CLOSE = 'viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/>';
  const WARNING = 'viewBox="0 0 24 22"><path class="w-sign" d="M10.3 1.9a2 2 0 0 1 3.4 0l9 15.6a2 2 0 0 1-1.7 3H3a2 2 0 0 1-1.7-3z"/><path class="w-mark" d="M12 7.2v6"/><path class="w-mark" d="M12 16.6v.1"/>';
  const TENT = 'viewBox="0 0 40 30"><path class="b-tent" d="M1 30Q14 19 20 4Q26 19 39 30Z"/><path class="b-pole" d="M19.2 0h1.6v6h-1.6z"/>';
  const SLOPES = ["M1 28L7 19.8L14 21.8L20 19.6L27 21.8L33.4 19.8L39 28Z", "M8.3 18L13 11.6L17 13.4L21 11.6L24.8 13.2L28 11L32.2 18L27 19.8L20 17.6L14 19.8Z", "M14.2 9.9L19.6 2L25 10.4L24.6 11.2L21 9.6L17 11.4Z"];
  const peak = (level) => drawing(`viewBox="0 0 40 30">${SLOPES.map((slope, at) => `<path${at < level ? ' class="on"' : ""} d="${slope}"/>`).join("")}`, "peak");
  // The horizon the field stands on: far mountains, then near ones with a tent.
  const LAND = 'viewBox="0 0 1200 60" preserveAspectRatio="xMidYMax slice"><path class="f-star" d="M92 6h2v2h-2zM300 3h2v2h-2zM408 12h1.500v1.500h-1.500zM566 5h2v2h-2zM742 9h1.500v1.500h-1.500zM905 4h2v2h-2zM1098 8h2v2h-2z"/>'
    + '<path class="f-far" d="M0 60V40L64 26L112 38L196 10L262 34L318 24L372 38L452 14L520 36L570 28L622 40L706 6L782 34L836 24L892 38L976 12L1046 36L1110 22L1200 40V60Z"/>'
    + '<path class="f-near" d="M0 60V52L84 44L170 54L262 42L366 55L462 47L566 56L668 47L742 54L884 54L968 45L1052 54L1130 46L1200 53V60Z"/>'
    + '<path class="f-tent" d="M790 55Q804 45 810 30h1.600Q817 45 831 55Z"/><path class="f-light" d="M803.500 55Q809 47 810.800 38Q812.600 47 818 55Z"/>';

  // ---- What it reads, once.
  let loading = null, ready = null, told = null, facts = null, engine = null;
  const json = async (name, again) => {
    const answer = await fetch(`${root}search/${name}.json`, { cache: again ? "reload" : "no-cache" });
    if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
    return answer.json();
  };
  const load = () => {
    loading ??= (async () => {
      const both = (again) => Promise.all([json("index", again), json(lang, again)]);
      let [tools, [one, two]] = await Promise.all([import(new URL("search-engine.js", here)), both(false)]);
      // One of a day, the other of the day before, from the browser's cache.
      if (one.stamp !== two.stamp) [one, two] = await both(true);
      if (one.schema !== 1 || two.schema !== 1 || one.stamp !== two.stamp) throw new Error("not the same index");
      [engine, facts, told, ready] = [tools, one, two, tools.prepare(one, two)];
    })().catch((error) => { loading = null; throw error; });
    return loading;
  };

  // ---- Its window.
  let box = null, field = null, picks = null, status = null, body = null, shown = STEP;
  const build = () => {
    box = element("dialog", "find");
    box.setAttribute("aria-label", trigger.getAttribute("aria-label"));
    const top = element("form", "find-top");
    top.setAttribute("role", "search");
    const line = element("div", "find-field");
    field = Object.assign(element("input"), { type: "search", placeholder: trigger.dataset.hint, autocomplete: "off", spellcheck: false, enterKeyHint: "search" });
    field.setAttribute("aria-label", trigger.getAttribute("aria-label"));
    field.setAttribute("autocapitalize", "off");
    const close = Object.assign(element("button", "find-shut"), { type: "button" });
    close.setAttribute("aria-label", trigger.dataset.close);
    close.append(drawing(CLOSE, "find-icon"));
    line.append(drawing(LENS, "find-icon"), field, close);
    top.append(line, drawing(LAND, "find-land"));
    picks = element("fieldset", "find-consoles");
    status = element("p", "find-said");
    status.setAttribute("role", "status");
    body = element("div", "find-body");
    box.append(top, picks, status, body);
    document.body.append(box);

    top.addEventListener("submit", (event) => {
      event.preventDefault();
      if (touch.matches) field.blur(); else if (field.value.trim()) body.querySelector(".hit a")?.click();
    });
    field.addEventListener("input", () => { shown = STEP; show(); });
    close.addEventListener("click", () => box.close());
    picks.addEventListener("change", () => { shown = STEP; show(); });
    // A press beside the window closes it; one that began inside does not.
    let outside = false;
    box.addEventListener("pointerdown", (event) => { outside = event.target === box; });
    box.addEventListener("click", (event) => { if (outside && event.target === box) box.close(); });
    // On a phone, the list takes the keyboard's place as soon as it is scrolled.
    body.addEventListener("touchmove", () => { if (document.activeElement === field) field.blur(); }, { passive: true });
    box.addEventListener("keydown", keys);
    box.addEventListener("close", () => {
      document.documentElement.classList.remove("finding");
      if (location.hash.startsWith("#find=")) history.replaceState(history.state, "", location.pathname + location.search);
    });
    // Coming back from a sheet finds the search as it was.
    body.addEventListener("click", (event) => {
      if (!event.target.closest("a") || event.metaKey || event.ctrlKey || event.shiftKey) return;
      if (location.hash && !location.hash.startsWith("#find=")) return;
      const now = new URLSearchParams({ find: field.value.trim(), ...(chosen() ? { on: chosen() } : {}) });
      if (field.value.trim()) history.replaceState(history.state, "", `${location.pathname}${location.search}#${now}`);
    });
    // The keyboard of a phone covers the page without making it smaller.
    const fit = () => box.style.setProperty("--find-high", `${Math.round(visualViewport.height)}px`);
    window.visualViewport?.addEventListener("resize", () => { if (box.open) fit(); });
    box.fit = window.visualViewport ? fit : () => {};
  };

  const chosen = () => (picks.childElementCount ? picks.querySelector("input:checked").value : box.wanted);

  // The arrows go from the field to the answers and back; a letter typed on an answer goes to the field.
  function keys(event) {
    if (event.key === "Escape") { event.preventDefault(); box.close(); return; }
    if (event.isComposing || event.metaKey || event.ctrlKey || event.altKey) return;
    const inside = document.activeElement;
    if (picks.contains(inside)) return;
    const links = [...body.querySelectorAll(".hit a, .need, .find-more, .find-add")];
    const at = links.indexOf(inside);
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (step && links.length) {
      event.preventDefault();
      const next = at + step;
      if (next < 0) field.focus(); else links[Math.min(next, links.length - 1)].focus();
    } else if (at >= 0 && event.key === "Home") { event.preventDefault(); links[0].focus(); }
    else if (at >= 0 && event.key === "End") { event.preventDefault(); links.at(-1).focus(); }
    else if (at >= 0 && ((event.key.length === 1 && event.key !== " ") || event.key === "Backspace")) field.focus();
  }

  // ---- What it shows.
  const put = (into, text, words) => { for (const [piece, found] of engine.marked(text, words)) into.append(found ? element("mark", "", piece) : piece); return into; };
  const danger = (kind, words) => { const one = element("span", `danger ${kind}`); one.append(drawing(WARNING, "warning"), words); return one; };
  const tile = (app) => {
    if (!app.icon) return drawing(`viewBox="0 0 56 56">${facts.categories[app.category]}`, `tile c-${app.category}`);
    const icon = Object.assign(element("img", "tile logo"), { alt: "", width: 48, height: 48, loading: "lazy", decoding: "async" });
    icon.src = root + (app.icon === 1 ? `pictures/${app.id}/icon.webp` : app.icon);
    return icon;
  };
  const row = (app, words, console) => {
    const item = element("li", "hit"), what = element("div", "hit-what"), name = element("a"), marks = element("div", "hit-marks");
    name.href = `${home}app/${app.id}/`;
    put(name, app.name, words);
    const title = element("p", "hit-name");
    title.append(name, " ", put(element("small"), app.author, words));
    const about = put(element("p"), app.summary, words);
    if (app.english) about.lang = "en";
    what.append(title, about);
    const why = engine.reason(app, words);
    if (why) { const more = put(element("p", "hit-why"), why, words); if (app.english) more.lang = "en"; what.append(more); }
    // The risks first, then the level.
    const may = engine.mayCrash(app, console) && !app.risks.includes("crash");
    marks.append(...app.risks.map((kind) => danger(kind, told.risks[kind])), ...(may ? [danger("crash", told.risks.may)] : []));
    if (app.level !== null) {
      const level = element("span", "level");
      level.append(peak(app.level), element("span", "sr", `${told.words.qual_word}: `), told.levels[app.level]);
      marks.append(level);
    }
    marks.append(element("small", "hit-consoles", Object.keys(app.consoles).map((key) => facts.consoles[key] ?? key).join(", ")));
    item.append(tile(app), what, marks);
    return item;
  };
  const needs = () => {
    const list = element("ul", "find-needs");
    for (const [key, [need, name]] of Object.entries(told.needs)) {
      const item = element("li"), button = Object.assign(element("button", "need"), { type: "button" });
      button.append(drawing(`viewBox="0 0 56 56">${facts.categories[key]}`, `tile c-${key}`), element("span", "", need || name));
      button.addEventListener("click", () => {
        field.value = need || name;
        shown = STEP;
        if (!touch.matches) field.focus();
        show();
      });
      item.append(button);
      list.append(item);
    }
    return list;
  };
  const propose = () => { const link = element("a", "find-add", told.words.find_missing); link.href = `${home}yours/`; return link; };
  const hints = () => {
    const line = element("p", "find-keys");
    for (const [sign, key] of [["↑ ↓", "find_move"], ["↵", "find_open"], ["Esc", "find_leave"]]) { const one = element("span"); one.append(element("kbd", "", sign), ` ${told.words[key]}`); line.append(one); }
    line.setAttribute("aria-hidden", "true");
    return line;
  };
  const consoles = (counts, total) => {
    if (!picks.childElementCount) {
      picks.append(element("legend", "sr", told.words.find_consoles));
      for (const [key, name] of [["", told.words.console_all], ...Object.entries(facts.consoles)]) {
        const label = element("label", "chip"), inside = element("span", "", `${name} `);
        label.append(Object.assign(element("input"), { type: "radio", name: "find-console", value: key, checked: key === box.wanted }), inside);
        inside.append(element("small"));
        picks.append(label);
      }
      box.append(hints());
    }
    for (const label of picks.querySelectorAll("label")) {
      const { value } = label.querySelector("input"), number = value ? counts?.[value] : total;
      label.querySelector("small").textContent = counts ? number : "";
      label.classList.toggle("empty", counts !== null && !number);
    }
  };
  const say = (count) => { status.replaceChildren(...told.words.found.split("{n}").flatMap((words, at) => (at ? [element("b", "", String(count)), words] : [words]))); };

  function show(keep = false) {
    if (!ready) return;
    const query = field.value.trim();
    if (!keep) body.scrollTop = 0;
    box.classList.toggle("asked", Boolean(query));
    if (!query) {
      consoles(null, 0);
      status.replaceChildren(told.words.needs_title);
      body.replaceChildren(needs(), propose());
      return;
    }
    const console = chosen(), { apps, counts, total, close, words } = engine.search(ready, query, console);
    consoles(counts, total);
    const list = element("ul", "hits");
    list.append(...apps.slice(0, shown).map((app) => row(app, words, console)));
    const after = [];
    if (apps.length > shown) {
      const more = Object.assign(element("button", "button find-more", told.words.s_rest), { type: "button" });
      more.addEventListener("click", () => { const at = shown; shown += STEP * 2; show(true); body.querySelectorAll(".hit a")[at]?.focus(); });
      after.push(more);
    }
    if (apps.length) {
      if (close) status.replaceChildren(told.words.find_close); else { say(apps.length); status.append(element("span", "find-order", told.words.find_order)); }
      body.replaceChildren(list, ...after, propose());
      return;
    }
    status.replaceChildren(told.words.none_title);
    const none = element("div", "find-none");
    none.append(drawing(TENT, "tent dark"), element("p", "", told.words.find_none));
    if (total) {
      const other = Object.assign(element("button", "button", told.words.find_other.replace("{n}", total)), { type: "button" });
      other.addEventListener("click", () => { picks.querySelector("input").checked = true; if (!touch.matches) field.focus(); show(); });
      none.append(other);
    }
    body.replaceChildren(none, needs(), propose());
  }

  function open(query = "", console = "") {
    if (!box) build();
    if (box.open) return;
    box.wanted = console;
    field.value = query;
    shown = STEP;
    box.fit();
    document.documentElement.classList.add("finding");
    document.querySelector("#menu:popover-open")?.hidePopover();
    box.showModal();
    // At once, in the same press: a phone opens its keyboard only then.
    field.focus();
    const first = () => { if (!Object.hasOwn(facts.consoles, box.wanted)) box.wanted = ""; for (const one of picks.querySelectorAll("input")) one.checked = one.value === box.wanted; show(); };
    if (ready) { first(); return; }
    box.setAttribute("aria-busy", "true");
    const wait = () => load().then(first, failed).finally(() => box.removeAttribute("aria-busy"));
    const failed = () => {
      const again = Object.assign(element("button", "button", trigger.dataset.retry), { type: "button" });
      const none = element("div", "find-none");
      again.addEventListener("click", () => { body.replaceChildren(); box.setAttribute("aria-busy", "true"); field.focus(); wait(); });
      none.append(drawing(TENT, "tent dark"), element("p", "", trigger.dataset.failed), again);
      body.replaceChildren(none);
    };
    wait();
  }

  // ---- The ways to it.
  trigger.setAttribute("role", "button");
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.addEventListener("click", (event) => { if (event.metaKey || event.ctrlKey || event.shiftKey) return; event.preventDefault(); open(); });
  trigger.addEventListener("keydown", (event) => { if (event.key === " ") { event.preventDefault(); open(); } });
  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.isComposing || document.querySelector("dialog[open]")) return;
    const slash = event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !event.target.closest("input, textarea, select, [contenteditable]");
    const k = event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey;
    if (slash || k) { event.preventDefault(); open(); }
  });
  // The home page's field answers as one types, on the console chosen if one was.
  const first = page === "home" && document.querySelector(".finder input[type=search]");
  if (first) {
    let picked = false;
    try { picked = Boolean(localStorage.getItem("bivouac-console")); } catch { /* None kept. */ }
    first.form.addEventListener("change", (event) => { if (event.target.name === "console") picked = true; });
    const on = () => { const typed = first.value; first.value = ""; open(typed, picked ? first.form.elements.console.value : ""); };
    first.addEventListener("click", () => { first.blur(); on(); });
    first.addEventListener("input", (event) => { if (!event.isComposing) on(); });
    first.addEventListener("compositionend", on);
  }
  for (const button of document.querySelectorAll("[data-find]")) button.addEventListener("click", () => open(document.querySelector(".filters [name=q]")?.value ?? ""));
  const address = () => {
    if (!location.hash.startsWith("#find=")) return;
    const wanted = new URLSearchParams(location.hash.slice(1));
    open(wanted.get("find"), wanted.get("on") ?? "");
  };
  addEventListener("hashchange", address);
  address();
})();
