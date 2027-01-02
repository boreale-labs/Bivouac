// Bivouac's own script: the console remembered, the catalogue's filters, dates
// said from today, a fingerprint copied, and an author's repository looked up. Every page reads whole without it.
(() => {
  "use strict";
  const { page, lang, root } = document.body.dataset;
  const all = (selector, inside = document) => [...inside.querySelectorAll(selector)];
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  // The console, kept for the next visit; private windows may refuse.
  const KEY = "bivouac-console";
  const kept = {
    get() { try { return localStorage.getItem(KEY) || ""; } catch { return ""; } },
    set(value) { try { value ? localStorage.setItem(KEY, value) : localStorage.removeItem(KEY); } catch { /* Not kept. */ } },
  };

  // A mark or a place on a mountain opens the part it leads to, and stays lit with it (the pages that explain; a sheet has sheet.js).
  const ways = page === "sheet" ? [] : all('a[href^="#"]').map((way) => [way, document.getElementById(way.hash.slice(1))]).filter(([, part]) => part?.matches("details.leaf"));
  const light = () => { for (const [way, part] of ways) { way.classList.toggle("on", part.open); way.setAttribute("aria-expanded", part.open); } };
  const reach = (part, behavior) => { part.open = true; part.scrollIntoView({ block: "nearest", behavior }); };
  for (const [way, part] of ways) {
    way.setAttribute("role", "button");
    way.setAttribute("aria-controls", part.id);
    way.addEventListener("keydown", (event) => { if (event.key === " ") { event.preventDefault(); way.click(); } });
    way.addEventListener("click", (event) => {
      event.preventDefault();
      history.replaceState(history.state, "", way.hash);
      reach(part, still.matches ? "instant" : "smooth");
    });
    part.addEventListener("toggle", light);
  }
  light();
  const unfold = () => {
    const part = page !== "sheet" && location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (part && part.matches("details.leaf")) { part.open = true; part.scrollIntoView(); }
  };
  unfold();
  addEventListener("hashchange", unfold);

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

  const copies = (inside) => {
    for (const button of navigator.clipboard ? all(".copy", inside) : []) {
      const label = button.textContent;
      button.hidden = false;
      button.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(button.dataset.copy); } catch { return; }
        window.borealeCount?.("copy", button.closest("[id]")?.id);
        button.textContent = button.dataset.done;
        button.classList.add("done");
        setTimeout(() => { button.textContent = label; button.classList.remove("done"); }, 1800);
      });
    }
  };

  // The captures, whole, over the page: a row that a finger, the arrows or the keys move; a press beside one closes it.
  const captures = (inside) => {
    const shots = inside.querySelector("#shots");
    const links = shots ? all("a.shot", shots) : [];
    if (!links.length || !window.HTMLDialogElement) return;
    const make = (name, more = {}) => Object.assign(document.createElement(name), more);
    const viewer = make("dialog", { className: "viewer" });
    const row = make("ul");
    const count = make("p", { className: "count" });
    const button = (name, sign, press) => {
      const one = make("button", { type: "button", className: name, textContent: sign });
      one.setAttribute("aria-label", shots.dataset[name]);
      one.addEventListener("click", press);
      return one;
    };
    const pictures = links.map((link) => {
      const small = link.firstElementChild;
      const place = make("li");
      const picture = make("img", { alt: small.alt, decoding: "async" });
      picture.width = small.getAttribute("width");
      picture.height = small.getAttribute("height");
      const facts = link.nextElementSibling;
      place.append(picture, ...(facts ? [facts.cloneNode(true)] : []));
      row.append(place);
      return picture;
    });
    const steps = links.length > 1 ? [button("before", "‹", () => go(at - 1)), button("next", "›", () => go(at + 1))] : [];
    let at = 0;
    const show = (index) => {
      at = index;
      viewer.setAttribute("aria-label", pictures[at].alt);
      count.textContent = links.length > 1 ? `${at + 1} / ${links.length}` : "";
      steps.forEach((step, side) => { step.disabled = side ? at === links.length - 1 : at === 0; });
      // The one looked at and those beside it; the small ones, already here, hold their place until then.
      for (const near of [at, at + 1, at - 1]) {
        const picture = pictures[near];
        if (!picture || picture.src) continue;
        const small = links[near].firstElementChild;
        picture.style.backgroundImage = `url("${small.currentSrc || small.src}")`;
        // The address alone: a link to the pictures' site is tagged as any link to another of ours, and the tags would
        // have the browser fetch again what the small one's srcset may have brought.
        picture.src = links[near].href.split("?")[0];
      }
    };
    const go = (index, smooth = true) => {
      if (index < 0 || index >= links.length) return;
      row.scrollTo({ left: row.clientWidth * index, behavior: smooth && !still.matches ? "smooth" : "instant" });
      show(index);
    };
    row.addEventListener("scroll", () => {
      const seen = Math.round(row.scrollLeft / row.clientWidth);
      if (viewer.open && seen !== at && pictures[seen]) show(seen);
    }, { passive: true });
    viewer.append(row, count, button("close", "×", () => viewer.close()), ...steps);
    document.body.append(viewer);
    viewer.addEventListener("click", (event) => { if (!event.target.closest("img, p, button")) viewer.close(); });
    viewer.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (step) { event.preventDefault(); go(at + step); }
    });
    // The capture pressed grows into its whole self, and the one left goes back to its place.
    const from = (picture, change, to) => {
      if (!document.startViewTransition || still.matches) { change(); return; }
      picture.style.viewTransitionName = "shot";
      document.startViewTransition(() => { picture.style.viewTransitionName = ""; change(); to().style.viewTransitionName = "shot"; })
        .finished.finally(() => { to().style.viewTransitionName = ""; });
    };
    // At the top of a sheet, one is shown in large: the arrows, a swipe or a small one under it change it, and so does
    // time, until someone chooses one.
    let pick = () => {};
    let stop = () => {};
    let turn = () => {};
    if (links.length > 1 && document.body.dataset.page === "sheet") {
      const list = links[0].closest("ul");
      const thumbs = make("div", { className: "thumbs" });
      const stage = make("div", { className: "stage" });
      // The large ones are asked for as their turn comes: until then, only the small one its thumbnail shows.
      const large = links.map((link) => link.firstElementChild.getAttribute("srcset"));
      links.slice(1).forEach((link) => link.firstElementChild.removeAttribute("srcset"));
      const fetched = (index) => {
        const picture = links[index].firstElementChild;
        if (large[index] && !picture.hasAttribute("srcset")) picture.setAttribute("srcset", large[index]);
      };
      // It turns by itself only in sight and left alone: not under the pointer, the keyboard or the whole view,
      // and never when the device asks for less motion.
      let here = 0, playing = true, hovered = false, focused = false, seen = false, timer = 0;
      turn = () => {
        clearTimeout(timer);
        if (playing && seen && !hovered && !focused && !still.matches && !document.hidden && !viewer.open) {
          timer = setTimeout(() => { pick(here + 1); turn(); }, 7000);
        }
      };
      const draw = (paths) => `<svg viewBox="0 0 24 24" aria-hidden="true">${paths}</svg>`;
      const toggle = make("button", { type: "button", className: "turn play", hidden: still.matches });
      const mark = () => {
        toggle.setAttribute("aria-label", shots.dataset[playing ? "pause" : "play"]);
        toggle.innerHTML = draw(playing ? '<path d="M9 6v12M15 6v12"/>' : '<path class="full" d="M8 5.5v13l11-6.5z"/>');
      };
      stop = () => { playing = false; mark(); turn(); };
      const choose = (index) => { stop(); pick(index); };
      const arrow = (name, path, step) => {
        const one = make("button", { type: "button", className: `turn ${name}`, innerHTML: draw(path) });
        one.setAttribute("aria-label", shots.dataset[name]);
        one.addEventListener("click", () => choose(here + step));
        return one;
      };
      const small = links.map((link, index) => {
        const one = make("button", { type: "button" });
        one.setAttribute("aria-label", link.firstElementChild.alt);
        one.append(make("img", { src: link.firstElementChild.getAttribute("src"), alt: "", loading: "lazy", decoding: "async" }));
        one.addEventListener("click", () => choose(index));
        thumbs.append(one);
        return one;
      });
      pick = (index) => {
        here = (index + links.length) % links.length;
        const held = list.contains(document.activeElement);
        links.forEach((link, other) => {
          link.parentElement.classList.toggle("on", other === here);
          small[other].setAttribute("aria-pressed", String(other === here));
        });
        if (held) links[here].focus({ preventScroll: true });
        fetched(here);
        fetched((here + 1) % links.length);
      };
      toggle.addEventListener("click", () => {
        playing = !playing;
        // Asked to go on: it does, though the pointer or the keyboard is still on the button.
        if (playing) hovered = focused = false;
        mark();
        turn();
      });
      // A finger swiped across the large one goes to the next or the one before, without opening it.
      let from = null, swiped = false;
      list.addEventListener("pointerdown", (event) => { swiped = false; from = event.pointerType === "mouse" ? null : [event.clientX, event.clientY]; });
      list.addEventListener("pointerup", (event) => {
        if (!from) return;
        const across = event.clientX - from[0], down = event.clientY - from[1];
        from = null;
        if (Math.abs(across) < 40 || Math.abs(across) < Math.abs(down) * 1.5) return;
        swiped = true;
        choose(here + (across < 0 ? 1 : -1));
      });
      list.addEventListener("click", (event) => {
        if (!swiped) return;
        swiped = false;
        event.preventDefault();
        event.stopPropagation();
      }, true);
      shots.addEventListener("keydown", (event) => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
        if (!step || event.altKey || event.metaKey || event.ctrlKey || viewer.contains(event.target)) return;
        event.preventDefault();
        choose(here + step);
      });
      shots.addEventListener("pointerenter", (event) => { if (event.pointerType === "mouse") { hovered = true; turn(); } });
      shots.addEventListener("pointerleave", () => { hovered = false; turn(); });
      shots.addEventListener("focusin", (event) => { if (event.target.matches(":focus-visible")) { focused = true; turn(); } });
      shots.addEventListener("focusout", (event) => { if (!shots.contains(event.relatedTarget)) { focused = false; turn(); } });
      document.addEventListener("visibilitychange", turn);
      still.addEventListener("change", () => { toggle.hidden = still.matches; turn(); });
      shots.classList.add("picks");
      list.before(stage);
      stage.append(list, arrow("before", '<path d="M14.5 5.5 8 12l6.5 6.5"/>', -1), arrow("next", '<path d="M9.5 5.5 16 12l-6.5 6.5"/>', 1), toggle);
      stage.after(thumbs);
      mark();
      pick(0);
      if (window.IntersectionObserver) {
        new IntersectionObserver(([entry]) => { seen = entry.intersectionRatio >= 0.5; turn(); }, { threshold: 0.5 }).observe(stage);
      }
    }
    viewer.addEventListener("close", () => { pick(at); links[at].focus({ preventScroll: true }); turn(); });
    links.forEach((link, index) => link.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      stop();
      from(link.firstElementChild, () => { viewer.showModal(); go(index, false); }, () => pictures[index]);
    }));
  };

  const ready = (inside) => { recent(inside); copies(inside); captures(inside); };
  ready(document);
  // What comes after the page: a row of a list, the rest of a sheet (once.js).
  document.addEventListener("rows", (event) => ready(event.detail));

  // The device chosen, in sight on its line, without moving the page.
  const inSight = (row, smooth = false) => {
    const one = row?.querySelector("input:checked, [aria-current]")?.parentElement.closest("label") ?? row?.querySelector("[aria-current]");
    if (one) row.scrollTo({ left: one.offsetLeft - (row.clientWidth - one.offsetWidth) / 2, behavior: smooth && !still.matches ? "smooth" : "instant" });
  };
  for (const row of all(".devices-row, .pick")) inSight(row);
  // For a line that shows later (camp.js, compare.js).
  window.deviceInSight = inSight;

  // The catalogue lights the device of the last visit.
  if (page === "apps" && kept.get()) document.getElementById(kept.get())?.querySelector("a")?.classList.add("chosen-one");

  // A console's list is the console chosen, from there too.
  for (const link of all("nav.devices a")) link.addEventListener("click", () => kept.set(link.dataset.console));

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
    if (["console", "category", "q", "state", "model", "level", "does", "sort"].some((name) => asked.has(name))) {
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

  // "Help the camp": the missions of one device at a time, the one kept; without script, all of them.
  const help = page === "help" ? document.querySelector(".help-devices") : null;
  if (help?.elements.console) {
    const show = () => { for (const one of all(".help-of")) one.hidden = one.dataset.console !== help.elements.console.value; };
    if (!choose(help, "console", new URLSearchParams(location.search).get("console"))) choose(help, "console", kept.get());
    help.addEventListener("change", () => { kept.set(help.elements.console.value); show(); });
    show();
    inSight(help.querySelector(".devices-row"), false);
  }

  // The home page's search: the last console, and an address without what was not chosen.
  const finder = page !== "lost" && document.querySelector(".finder:not(.own)");
  if (finder) {
    // The console chosen is the whole page's: the day's find, the needs it can answer, its news. Each says it, and changes it.
    const names = new Map(all("input[name=console]", finder).map((input) => [input.value, input.nextElementSibling.textContent]));
    const badges = all("#trove .section-head, #needs .section-head, #new .section-head").map((head) => {
      const badge = document.createElement("label");
      const select = document.createElement("select");
      const name = document.createElement("b");
      badge.className = "on-device chosen-one";
      select.setAttribute("aria-label", finder.querySelector("legend").textContent);
      for (const [value, text] of names) select.add(new Option(text, value));
      select.addEventListener("change", () => { choose(finder, "console", select.value); chosen(); });
      badge.append(finder.querySelector(".dv").cloneNode(true), name, select);
      head.append(badge);
      return { badge, select, name };
    });
    document.querySelector(".consoles-all")?.classList.add("one");
    const follow = () => {
      const console = finder.elements.console.value;
      for (const { badge, select, name } of badges) {
        select.value = console;
        name.textContent = names.get(console);
        badge.querySelector("use").setAttribute("href", `#dv-${console}`);
      }
      for (const need of all(".needs li")) {
        const number = JSON.parse(need.dataset.counts)[console] ?? 0;
        need.hidden = !number;
        need.querySelector("small").textContent = window.once.number(number);
        need.querySelector("a").href = `${finder.action}${console}/?category=${need.dataset.category}`;
      }
      for (const one of all(".consoles-all .console")) one.classList.toggle("other", one.dataset.console !== console);
      finding?.(console);
    };
    const chosen = () => {
      kept.set(finder.elements.console.value);
      follow();
      inSight(finder.querySelector(".devices-row"), true);
    };
    // The day's find: another one at each press, from the console's file, and round again.
    const find = document.getElementById("trove");
    const next = find?.querySelector(".trove-next");
    let finding = null;
    if (find) {
      const turns = new Map();
      const of = (console) => find.querySelector(`.trove-of[data-console="${console}"]`);
      finding = (console) => {
        const own = of(console);
        for (const one of all(".trove-of", find)) one.hidden = one !== own;
        find.hidden = !own;
        next.hidden = !(own?.dataset.more > 1);
      };
      next.addEventListener("click", async () => {
        const console = finder.elements.console.value;
        let finds;
        try { ({ finds } = await window.once.read(`${find.dataset.finds}${console}.json`)); } catch { return; }
        const at = ((turns.get(console) ?? 0) + 1) % finds.length;
        turns.set(console, at);
        window.borealeCount?.("more", "find");
        const card = window.once.made(finds[at]);
        // Its picture is there before it is: nothing opens empty.
        const picture = card.querySelector(".trove-shot img");
        if (picture) { picture.loading = "eager"; await Promise.race([picture.decode().catch(() => {}), new Promise((done) => { setTimeout(done, 700); })]); }
        const put = () => {
          const own = of(console);
          own.replaceChildren(card);
          document.dispatchEvent(new CustomEvent("rows", { detail: own }));
        };
        if (!document.startViewTransition || still.matches) { put(); return; }
        document.documentElement.classList.add("troving");
        document.startViewTransition(put).finished.finally(() => document.documentElement.classList.remove("troving"));
      });
    }
    choose(finder, "console", kept.get());
    follow();
    inSight(finder.querySelector(".devices-row"));
    finder.addEventListener("change", chosen);
    finder.addEventListener("submit", (event) => {
      event.preventDefault();
      kept.set(finder.elements.console.value);
      location.href = listOf(finder.action, new FormData(finder));
    });
  }

  // For authors: the sheet a repository already has, or else the form, told which repository.
  const own = document.querySelector(".own");
  if (own) {
    const sheets = () => fetch(`${root}apps/repositories.json`).then((answer) => answer.json()).then((found) => (found.schema === 1 ? found.apps : {})).catch(() => ({}));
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
    own.addEventListener("submit", async (event) => {
      event.preventDefault();
      const [, repository] = field.value.trim().match(/^(?:https?:\/\/)?(?:www\.)?(?:github\.com\/)?([a-z\d-]+\/[\w.-]+?)(?:\.git)?\/?(?:[/?#]\S*)?$/i) ?? [];
      if (!repository) {
        said.textContent = said.dataset.wrong;
        field.setAttribute("aria-invalid", "true");
        field.focus();
        return;
      }
      const [id, name] = (await sheets())[repository.toLowerCase()] ?? [];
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
  // The page has the first rows; the others, and what they are all sorted and searched by, come when something is asked of the list.
  const rows = new Map(all(".app", list).map((row) => [row.dataset.id, row]));
  const total = Number(filters.dataset.total);
  let apps = null;
  let finds = null;
  const load = async (words) => {
    apps ??= (await window.once.rows(filters.dataset.console)).map((app, index) => ({ downloads: 0, level: 0, grade: 0, depth: 0, rising: 0, ...app, index }));
    if (words) finds ??= await window.once.search();
  };
  const rowOf = (app) => {
    if (!rows.has(app.id)) rows.set(app.id, app.make());
    return rows.get(app.id);
  };
  const chips = all(".chip", filters).map((chip) => ({ chip, value: chip.querySelector("input").value, count: chip.querySelector("small") }));

  const read = () => ({
    q: filters.elements.q.value.trim(), state: filters.elements.state?.checked ? "up" : "", asks: filters.elements.asks?.checked ? "game" : "",
    model: filters.elements.model?.value ?? "", level: filters.elements.level?.value ?? "", does: filters.elements.does?.value ?? "",
    category: filters.elements.category.value, sort: filters.elements.sort.value,
  });
  // What goes deep weighs 10 or more (site_parts.py, order).
  const does = { files: (app) => app.depth < 10 && app.reach === "files", deep: (app) => app.depth >= 10 };
  // "one": all but what is only for another model; "made-one": what is for that one.
  const suits = (app, model) => (model.startsWith("made-") ? app.model === model.slice(5) : !model || !app.only || app.model === model);
  const fits = (app, now) => (!now.state || app.state === "up") && (!now.asks || app.asks) && suits(app, now.model) && app.level >= Number(now.level) && (does[now.does]?.(app) ?? true);

  const more = document.querySelector(".more-of");
  // Where to begin, among the first rows until something is asked.
  const begin = list.querySelector(".apps-break");
  const first = filters.elements.sort.options[0], used = first.textContent;
  // Half as many on a phone, where each takes four times the height.
  const FIRST = matchMedia("(max-width: 37.5em)").matches ? 20 : 40;
  let most = FIRST;
  more.addEventListener("click", async (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    const next = Math.min(most, all(":scope > .app", list).length);
    most = Infinity;
    window.borealeCount?.("more", "list");
    if (await update()) all(":scope > .app", list)[next]?.querySelector("a").focus();
  });

  // Shows what is asked, once what it takes is here; only the last thing asked. Without the network, the page with every name.
  let asked = 0;
  async function update(smooth = false) {
    const mine = ++asked;
    try { await load(Boolean(filters.elements.q.value.trim())); } catch { location.href = more.querySelector("a").href; return false; }
    if (mine !== asked) return false;
    if (smooth && document.startViewTransition && !still.matches) document.startViewTransition(show); else show();
    return true;
  }

  function show() {
    const now = read();
    // The words are looked for as the search over every console does, and answered in its order.
    const answer = now.q ? finds.engine.search(finds.ready, now.q, filters.dataset.console) : null;
    const place = answer && new Map(answer.apps.map(({ id }, at) => [id, at]));
    if (answer) filters.elements.q.dataset.audienceFound = answer.apps.length;
    const matching = apps.filter((app) => fits(app, now) && (!place || place.has(app.id)));
    const shown = new Set(matching.filter((app) => !now.category || app.category === now.category));
    const order = { name: (a, b) => a.name.localeCompare(b.name, lang), date: (a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.index - b.index),
      level: (a, b) => b.grade - a.grade || a.index - b.index, least: (a, b) => a.depth - b.depth || a.index - b.index, rising: (a, b) => b.rising - a.rising || a.index - b.index,
      likes: (a, b) => (window.likes?.of(b.id) ?? 0) - (window.likes?.of(a.id) ?? 0) || a.index - b.index }[now.sort]
      ?? (place ? (a, b) => place.get(a.id) - place.get(b.id) : (a, b) => a.index - b.index);
    // The first ones, then all: several hundred rows are heavy for a phone.
    list.replaceChildren(...[...shown].sort(order).slice(0, most).map(rowOf));
    more.hidden = shown.size <= most;
    for (const { chip, value, count } of chips) {
      const number = value ? matching.filter((app) => app.category === value).length : matching.length;
      count.textContent = window.once.number(number);
      chip.classList.toggle("empty", !number);
    }
    const [before, after] = filters.dataset.found.split("{n}");
    const number = document.createElement("b");
    number.textContent = window.once.number(shown.size);
    found.replaceChildren(before, number, after);
    if (answer?.close && shown.size) found.replaceChildren(finds.told.words.find_close);
    first.textContent = place ? first.dataset.asked : used;
    if (begin && !Object.values(now).some(Boolean)) {
      begin.hidden = false;
      list.insertBefore(begin, list.children[Number(list.dataset.begin)] ?? null);
    }
    // How many of these choices are made, on the button that hides them.
    const chosen = [now.model, now.level, now.does, now.sort, now.state, now.asks].filter(Boolean).length;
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
    if (filters.elements.asks) filters.elements.asks.checked = query.get("asks") === "game";
    if (!choose(filters, "category", query.get("category") || "")) choose(filters, "category", "");
    for (const name of ["model", "level", "does", "sort"]) {
      const field = filters.elements[name];
      if (field) field.value = [...field.options].some((one) => one.value === query.get(name)) ? query.get(name) : "";
    }
  }

  // The recommendations may come after the list was sorted by them (likes.js).
  document.addEventListener("likes", () => { if (filters.elements.sort.value === "likes") update(); });

  // The grade, what it changes and the order wait behind a button: the list comes first.
  const refine = filters.querySelector(".refine");
  refine.addEventListener("click", () => refine.setAttribute("aria-expanded", String(filters.classList.toggle("open"))));

  // Cards or rows, kept for the next visit: cards until the visitor asks for rows.
  const view = filters.querySelector(".view");
  const lay = (name) => {
    list.classList.toggle("showcase", name !== "list");
    for (const button of view.children) button.setAttribute("aria-pressed", String((button.dataset.view === "list") === (name === "list")));
  };
  try { lay(localStorage.getItem("bivouac-view")); } catch { /* Not kept. */ }
  view.hidden = false;
  view.addEventListener("click", (event) => {
    const name = event.target.closest("button")?.dataset.view;
    if (!name) return;
    lay(name);
    window.borealeCount?.("filter", `view=${name}`);
    try { localStorage.setItem("bivouac-view", name); } catch { /* Not kept. */ }
  });

  kept.set(filters.dataset.console);
  reset(new URLSearchParams(location.search));
  // Never seen and then gone, for who comes with something asked.
  if (begin) begin.hidden = Object.values(read()).some(Boolean);
  filters.classList.add("ready");
  more.hidden = total <= FIRST;
  for (const row of all(":scope > .app", list).slice(FIRST)) row.remove();
  if (Object.values(read()).some(Boolean)) update();

  // The needs stay under the header, on one line, however far the list is read. The room they had is kept: nothing moves.
  const bar = filters.querySelector(".filters-bar");
  const line = filters.querySelector(".chips");
  const chosenInSight = () => { const one = line.querySelector("input:checked").closest(".chip"); line.scrollTo({ left: one.offsetLeft - (line.clientWidth - one.offsetWidth) / 2, behavior: "instant" }); };
  const top = Number.parseFloat(getComputedStyle(bar).top) || 0;
  new IntersectionObserver(([mark]) => {
    const stuck = !mark.isIntersecting && mark.boundingClientRect.top < top + 1;
    if (stuck === bar.classList.contains("stuck")) return;
    const { height } = bar.getBoundingClientRect();
    bar.style.marginBottom = "";
    bar.classList.toggle("stuck", stuck);
    if (stuck) bar.style.marginBottom = `${height - bar.getBoundingClientRect().height}px`;
    chosenInSight();
  }, { rootMargin: `-${top + 1}px 0px 0px` }).observe(filters.querySelector(".filters-mark"));
  chosenInSight();
  // What is asked from down the list is answered from its first row.
  const toFirst = () => {
    const over = list.parentElement.querySelector(".filters-end").getBoundingClientRect().top - bar.getBoundingClientRect().bottom;
    if (bar.classList.contains("stuck") && over < 0) scrollBy({ top: over - 8, behavior: "instant" });
  };
  filters.addEventListener("submit", (event) => { event.preventDefault(); document.activeElement.blur(); });
  filters.addEventListener("input", (event) => { if (event.target.name === "q") update(); });
  // A need's title filters the list where it is.
  list.querySelector(".starts:not(.rising)")?.addEventListener("click", (event) => {
    const link = event.target.closest("h3 a");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    choose(filters, "category", new URL(link.href).searchParams.get("category"));
    window.borealeCount?.("filter", `category=${filters.elements.category.value}`);
    update(true).then(() => { toFirst(); filters.querySelector(".chip input:checked").focus({ preventScroll: true }); chosenInSight(); });
  });
  // The words to search are on their way before the first letter.
  filters.elements.q.addEventListener("focus", () => load(true).catch(() => {}), { once: true });
  filters.addEventListener("change", (event) => {
    if (event.target.name === "q") return;
    // A choice: the list goes from one to the other. Not for each letter typed.
    update(true).then(toFirst);
  });
  none.querySelector("button").addEventListener("click", () => {
    reset(new URLSearchParams());
    update();
    filters.elements.q.focus();
  });
})();
