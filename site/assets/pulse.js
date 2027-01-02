// « Life around the camp » on the home page (site/README.md): the latest tries, messages, recommendations and sheets
// that came thanks to someone, read from the branches `works` and `likes` when the visitor gets near. Shown only
// when there are FEW of them within DAYS; no count, and a person is named only if they asked (tools/campers.py).
(() => {
  "use strict";
  const DAYS = 30, FEW = 3, SHOWN = 6, DAY = 864e5;
  const RESULTS = ["works", "partly", "fails"];

  // Newest first, one of a kind for a homebrew; [] when there are too few.
  const recent = (answers, likes, now) => {
    const found = [];
    const campers = Array.isArray(answers?.campers) ? answers.campers : [];
    if (answers?.schema === 1) {
      for (const [sheet, reports] of Object.entries(answers.sheets ?? {})) {
        for (const one of Array.isArray(reports) ? reports : []) {
          if (!RESULTS.includes(one.result)) continue;
          const named = campers.some((camper) => camper.login === one.author && camper.tested?.includes(sheet));
          found.push({ kind: one.result, sheet, at: one.at, console: one.console, who: named ? one.author : "" });
        }
      }
      for (const one of Array.isArray(answers.arrived) ? answers.arrived : []) found.push({ kind: "added", sheet: one.sheet, at: one.at, who: one.login });
    }
    if (likes?.schema === 1) {
      for (const [sheet, last] of Object.entries(likes.last ?? {})) {
        for (const kind of ["commented", "liked"]) if (last[kind]) found.push({ kind, sheet, at: last[kind] });
      }
    }
    const seen = new Set();
    const kept = found.filter((one) => {
      const age = now - Date.parse(one.at);
      return age < DAYS * DAY && age > -DAY;
    }).sort((a, b) => Date.parse(b.at) - Date.parse(a.at)).filter((one) => {
      const key = `${one.kind} ${one.sheet}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
    return kept.length < FEW ? [] : kept;
  };
  // "yesterday", "3 days ago", in the page's language.
  const ago = (at, now, language) => {
    const day = (time) => Math.floor((time - new Date(time).getTimezoneOffset() * 6e4) / DAY);
    return new Intl.RelativeTimeFormat(language, { numeric: "auto" }).format(Math.min(0, day(Date.parse(at)) - day(now)), "day");
  };
  globalThis.pulse = { recent, ago };
  if (typeof document === "undefined") return;

  const part = document.querySelector(".pulse");
  if (!part) return;
  const read = async (address) => {
    const answer = await fetch(address, { cache: "no-cache", credentials: "omit", referrerPolicy: "no-referrer" });
    if (!answer.ok) throw new Error(answer.status);
    return answer.json();
  };
  const make = (tag, name, ...inside) => {
    const one = document.createElement(tag);
    if (name) one.className = name;
    one.append(...inside);
    return one;
  };

  const show = async () => {
    // Either file may be out of reach: the other still speaks.
    const [answers, likes] = await Promise.all([part.dataset.answers, part.dataset.likes].map((one) => read(one).catch(() => null)));
    const now = Date.now();
    const events = recent(answers, likes, now);
    if (!events.length) return;
    // {id: its name}: a homebrew that left the catalogue is not shown.
    const names = new Map(Object.values((await read(part.dataset.names)).apps));
    const shown = events.filter((one) => names.has(one.sheet)).slice(0, SHOWN);
    if (shown.length < FEW) return;
    const words = Object.fromEntries([...part.querySelector(".pulse-words").content.querySelectorAll("[data-w]")].map((one) => [one.dataset.w, one.textContent]));
    const consoles = JSON.parse(part.dataset.consoles);
    const language = document.documentElement.lang || "en";
    part.querySelector(".pulse-list").replaceChildren(...shown.map((one) => {
      const link = make("a", "", names.get(one.sheet));
      link.href = `${document.body.dataset.sheets}app/${encodeURIComponent(one.sheet)}/`;
      const did = one.kind === "added" ? words.added.replace("{name}", () => one.who) : words[one.kind];
      const more = [one.kind !== "added" && one.who ? words.by.replace("{name}", () => one.who) : "",
        Object.hasOwn(consoles, one.console ?? "") ? consoles[one.console] : "", ago(one.at, now, language)].filter(Boolean);
      return make("li", `pulse-one pulse-${one.kind}`, link, make("p", "pulse-did", did), make("p", "pulse-when", more.join(" · ")));
    }));
    part.hidden = false;
  };
  const start = () => show().catch(() => { /* Out of reach: the home page stays as it is. */ });
  if (!("IntersectionObserver" in window)) { start(); return; }
  const near = new IntersectionObserver((seen) => {
    if (!seen.some((one) => one.isIntersecting)) return;
    near.disconnect();
    start();
  }, { rootMargin: "900px 0px" });
  near.observe(document.querySelector(".pulse-at"));
})();
