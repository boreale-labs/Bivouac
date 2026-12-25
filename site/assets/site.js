// Bivouac's own script: the console remembered, the catalogue's filters, dates
// said from today, a fingerprint copied, and an author's repository looked up. Every page reads whole without it.
(() => {
  "use strict";
  const { page, lang } = document.body.dataset;
  const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  // The console, kept for the next visit; private windows may refuse.
  const KEY = "bivouac-console";
  const kept = {
    get() { try { return localStorage.getItem(KEY) || ""; } catch { return ""; } },
    set(value) { try { value ? localStorage.setItem(KEY, value) : localStorage.removeItem(KEY); } catch { /* Not kept. */ } },
  };

  // A recent day as people say it: "yesterday", "3 days ago"; the date stays in its title.
  const said = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  const today = Date.parse(new Date().toISOString().slice(0, 10));
  const recent = (inside) => {
    for (const time of all("time[datetime]", inside)) {
      const days = Math.round((today - Date.parse(time.dateTime)) / 864e5);
      if (days < 0 || days > 13) continue;
      time.title = time.textContent;
      time.textContent = said.format(-days, "day");
    }
  };
  recent(document);
  // The camp's rows come after the page (camp.js).
  document.addEventListener("rows", (event) => recent(event.detail));

  for (const button of all(".copy")) {
    if (!navigator.clipboard) break;
    const label = button.textContent;
    button.hidden = false;
    button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(button.dataset.copy); } catch { return; }
      button.textContent = button.dataset.done;
      button.classList.add("done");
      setTimeout(() => { button.textContent = label; button.classList.remove("done"); }, 1800);
    });
  }

  // The tile of the homebrew opened goes to its sheet, and back.
  for (const link of all(".app a")) {
    link.addEventListener("click", () => {
      if (page === "sheet") return;                 // Its own tile has the name already.
      for (const tile of all(".app .tile")) tile.style.viewTransitionName = "";
      link.closest(".app").querySelector(".tile").style.viewTransitionName = "tile";
    });
  }

  // A capture, whole, over the page: the arrows, the keys or a finger go to the next one, a press beside it closes it.
  const shots = document.querySelector("#shots");
  const links = shots ? all("a.shot", shots) : [];
  if (links.length && window.HTMLDialogElement) {
    const viewer = document.createElement("dialog");
    const picture = document.createElement("img");
    const said = document.createElement("div");
    const button = (name, sign, press) => {
      const one = document.createElement("button");
      one.type = "button";
      one.className = name;
      one.textContent = sign;
      one.setAttribute("aria-label", shots.dataset[name]);
      one.addEventListener("click", press);
      return one;
    };
    let at = 0;
    let from = null;
    const show = (index) => {
      at = (index + links.length) % links.length;
      const small = links[at].firstElementChild;
      const facts = links[at].nextElementSibling;
      // The small one, already here, holds the place until the whole one is.
      picture.style.backgroundImage = `url("${small.currentSrc || small.src}")`;
      picture.removeAttribute("src");
      Object.assign(picture, { alt: small.alt, width: small.getAttribute("width"), height: small.getAttribute("height"), src: links[at].href });
      said.replaceChildren(...(facts ? [facts.cloneNode(true)] : []));
      viewer.setAttribute("aria-label", small.alt);
    };
    viewer.className = "viewer";
    viewer.append(picture, said, button("close", "×", () => viewer.close()));
    if (links.length > 1) viewer.append(button("before", "‹", () => show(at - 1)), button("next", "›", () => show(at + 1)));
    document.body.append(viewer);
    viewer.addEventListener("click", (event) => {
      if (event.target === viewer) viewer.close();
    });
    viewer.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (step) show(at + step);
    });
    viewer.addEventListener("touchstart", (event) => { from = event.touches.length === 1 ? event.touches[0].clientX : null; }, { passive: true });
    viewer.addEventListener("touchend", (event) => {
      const moved = from === null ? 0 : event.changedTouches[0].clientX - from;
      from = null;
      if (Math.abs(moved) > 48 && links.length > 1) show(at + (moved < 0 ? 1 : -1));
    });
    links.forEach((link, index) => link.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      show(index);
      viewer.showModal();
    }));
  }

  // A console's list is the console chosen, from there too.
  for (const link of all("nav.pick a")) link.addEventListener("click", () => kept.set(link.dataset.console));

  // The address of a console's list, with only what was asked: from the search, or from an older link to the whole catalogue.
  const listOf = (base, fields) => {
    const asked = new Map(fields);
    const chosen = asked.get("console") || kept.get() || "switch";
    asked.delete("console");
    const query = new URLSearchParams([...asked].filter(([, value]) => value.trim()));
    return `${base}${chosen}/${query.size ? `?${query}` : ""}`;
  };
  if (page === "apps" && location.search) {
    const asked = new URLSearchParams(location.search);
    if (["console", "category", "q", "state", "level", "risk", "sort"].some((name) => asked.has(name))) {
      if (!document.getElementById(asked.get("console"))) asked.delete("console");
      location.replace(listOf("", asked));
      return;
    }
  }

  const choose = (form, name, value) => {
    const field = all(`input[name="${name}"]`, form).find((one) => one.value === value);
    if (field) field.checked = true;
    return Boolean(field);
  };

  // The home page's search: the last console, and an address without what was not chosen.
  const finder = document.querySelector(".finder:not(.own)");
  if (finder) {
    // The console chosen is the whole page's: the needs it can answer, and on a phone its news alone.
    const follow = () => {
      const console = finder.elements.console.value;
      for (const need of all(".needs li")) {
        const number = JSON.parse(need.dataset.counts)[console] ?? 0;
        need.hidden = !number;
        need.querySelector("small").textContent = number;
        need.querySelector("a").href = `${finder.action}${console}/?category=${need.dataset.category}`;
      }
      for (const one of all(".consoles-all .console")) one.classList.toggle("other", one.id !== console);
    };
    choose(finder, "console", kept.get());
    follow();
    finder.addEventListener("change", () => { kept.set(finder.elements.console.value); follow(); });
    finder.addEventListener("submit", (event) => {
      event.preventDefault();
      kept.set(finder.elements.console.value);
      location.href = listOf(finder.action, new FormData(finder));
    });
  }

  // For authors: the sheet a repository already has, or else the form, told which repository.
  const own = document.querySelector(".own");
  if (own) {
    const apps = JSON.parse(own.dataset.apps);
    const said = own.querySelector(".own-said");
    const known = own.querySelector(".own-known");
    const field = own.elements.repository;
    const note = said.textContent;
    const told = (form, fields) => `${form}&${new URLSearchParams(fields)}`;
    own.hidden = false;
    own.addEventListener("input", () => {
      said.textContent = note;
      field.removeAttribute("aria-invalid");
      known.hidden = true;
    });
    own.addEventListener("submit", (event) => {
      event.preventDefault();
      const [, repository] = field.value.trim().match(/^(?:https?:\/\/)?(?:www\.)?(?:github\.com\/)?([a-z\d-]+\/[\w.-]+?)(?:\.git)?\/?(?:[/?#]\S*)?$/i) ?? [];
      if (!repository) {
        said.textContent = said.dataset.wrong;
        field.setAttribute("aria-invalid", "true");
        field.focus();
        return;
      }
      const [id, name] = apps[repository.toLowerCase()] ?? [];
      if (!id) {
        location.href = told(own.dataset.add, { title: `Add: ${repository.split("/")[1]}`, repository: `https://github.com/${repository}` });
        return;
      }
      said.textContent = said.dataset.known.replace("{name}", () => name);
      known.querySelector("[data-way=sheet]").href = `${own.dataset.sheet}${id}/`;
      known.querySelector("[data-way=fix]").href = told(own.dataset.fix, { title: `Correct: ${name}`, id });
      known.querySelector("[data-way=remove]").href = told(own.dataset.remove, { title: `Withdraw: ${name}`, id });
      known.hidden = false;
    });
  }

  const filters = document.querySelector(".filters");
  if (!filters) return;
  const list = document.querySelector(".apps");
  const none = document.querySelector(".none");
  const found = document.querySelector(".found");
  const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const apps = all(".app", list).map((item, index) => ({
    item, index, words: plain(item.dataset.words), name: item.querySelector("h2").textContent, downloads: Number(item.dataset.downloads), category: item.dataset.category,
    state: item.dataset.state, level: Number(item.dataset.level), risk: Number(item.dataset.risk), reach: item.dataset.reach,
  }));
  const chips = all(".chip", filters).map((chip) => ({ chip, value: chip.querySelector("input").value, count: chip.querySelector("small") }));

  const read = () => ({
    q: filters.elements.q.value.trim(), state: filters.elements.state?.checked ? "up" : "",
    level: filters.elements.level?.value ?? "", risk: filters.elements.risk?.value ?? "",
    category: filters.elements.category.value, sort: filters.elements.sort.value,
  });
  // A documented risk weighs 10 or more (site_parts.py, order).
  const risky = { none: (app) => app.risk < 10, known: (app) => app.risk >= 10, files: (app) => app.risk < 10 && app.reach === "files" };
  const fits = (app, now, words) => (!now.state || app.state === "up") && app.level >= Number(now.level) && (risky[now.risk]?.(app) ?? true) && words.every((word) => app.words.includes(word));

  const more = document.querySelector(".more-of");
  let most = 40;
  more.addEventListener("click", () => {
    const next = most;
    most = Infinity;
    show();
    all(".app:not([hidden])", list)[next]?.querySelector("a").focus();
  });

  function show() {
    const now = read();
    const words = plain(now.q).split(/\s+/).filter(Boolean);
    const matching = apps.filter((app) => fits(app, now, words));
    const shown = new Set(matching.filter((app) => !now.category || app.category === now.category));
    const order = { name: (a, b) => a.name.localeCompare(b.name, lang), downloads: (a, b) => b.downloads - a.downloads || a.index - b.index,
      level: (a, b) => b.level - a.level || a.index - b.index, risk: (a, b) => a.risk - b.risk || a.index - b.index }[now.sort]
      ?? ((a, b) => a.index - b.index);
    // The first ones, then all: several hundred rows are heavy for a phone.
    let place = 0;
    list.append(...[...apps].sort(order).map((app) => { app.item.hidden = !shown.has(app) || ++place > most; return app.item; }));
    more.hidden = shown.size <= most;
    for (const { chip, value, count } of chips) {
      const number = value ? matching.filter((app) => app.category === value).length : matching.length;
      count.textContent = number;
      chip.classList.toggle("empty", !number);
    }
    const [before, after] = filters.dataset.found.split("{n}");
    const number = document.createElement("b");
    number.textContent = shown.size;
    found.replaceChildren(before, number, after);
    // How many of these choices are made, on the button that hides them.
    const chosen = [now.level, now.risk, now.sort, now.state].filter(Boolean).length;
    refine.querySelector("b").textContent = chosen || "";
    list.hidden = !shown.size;
    none.hidden = Boolean(shown.size);
    // The address says what is shown, to share it or come back to it.
    const query = new URLSearchParams(Object.entries(now).filter(([, value]) => value));
    history.replaceState(history.state, "", location.pathname + (query.size ? `?${query}` : "") + location.hash);
  }

  function reset(query) {
    filters.elements.q.value = query.get("q") || "";
    if (filters.elements.state) filters.elements.state.checked = query.get("state") === "up";
    if (!choose(filters, "category", query.get("category") || "")) choose(filters, "category", "");
    for (const name of ["level", "risk", "sort"]) {
      const field = filters.elements[name];
      if (field) field.value = [...field.options].some((one) => one.value === query.get(name)) ? query.get(name) : "";
    }
  }

  // On a phone, the level, the risk and the order wait behind a button: the list comes first.
  const refine = filters.querySelector(".refine");
  refine.hidden = false;
  refine.addEventListener("click", () => refine.setAttribute("aria-expanded", String(filters.classList.toggle("open"))));

  kept.set(filters.dataset.console);
  reset(new URLSearchParams(location.search));
  filters.classList.add("ready");
  show();
  filters.querySelector(".chip input:checked").closest(".chip").scrollIntoView({ block: "nearest", inline: "center" });
  filters.addEventListener("submit", (event) => { event.preventDefault(); document.activeElement.blur(); });
  filters.addEventListener("input", (event) => { if (event.target.name === "q") show(); });
  filters.addEventListener("change", (event) => {
    if (event.target.name === "q") return;
    // A choice: the list goes from one to the other. Not for each letter typed.
    if (document.startViewTransition && !still.matches) document.startViewTransition(show); else show();
  });
  none.querySelector("button").addEventListener("click", () => {
    reset(new URLSearchParams());
    show();
    filters.elements.q.focus();
  });
})();
