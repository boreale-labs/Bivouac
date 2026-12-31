// From one page to the next, a homebrew's icon and a collection's poster go to their place, and back (site.css asks for
// the transitions: a browser without them, or a visitor who wants less motion, sees none). Read before a page is first
// drawn, or its arrival would be missed: in the head (template.html), and at the top of frame.js.
(() => {
  "use strict";
  // No such transitions here, or already listening (frame.js runs twice).
  if (window.morph || !("onpagereveal" in window)) return;
  window.morph = true;
  // What goes: the pages of one, what holds a link to one and what moves there. Its own page names it in its style sheet.
  const KINDS = [
    { name: "tile", pages: /\/app\/[^/]+\/$/, holds: ".app, li, article", moves: ".tile", own: ".tile.large" },
    { name: "poster", pages: /\/collections\/[^/]+\/$/, holds: ".coll", moves: ".coll-cover", own: ".coll-poster .coll-cover" },
  ];
  let pressed = null, named = [];
  // The page left says its own address to the next one, in this tab only: under "no-referrer", the history does not.
  const LEFT = "bivouac-left";
  const left = () => { try { const path = sessionStorage.getItem(LEFT); return path && new URL(path, location.origin).href; } catch { return null; } };
  addEventListener("click", (event) => { pressed = event.target.closest?.("a[href]"); }, true);

  const give = (element, name) => { element.style.viewTransitionName = name; named.push(element); };
  const seen = (element) => { const box = element.getBoundingClientRect(); return box.width > 0 && box.bottom > 0 && box.top < innerHeight; };

  // Names, on this page, what the other one is about, when this page links to it.
  const meet = (transition, address, type, leaving) => {
    for (const element of named) element.style.viewTransitionName = "";
    named = [];
    if (!transition || !address) return;
    const { pathname } = new URL(address);
    const kind = KINDS.find((one) => one.pages.test(pathname));
    // A page with its own keeps it on the way to what it leads to, and takes it back from there; the other way round,
    // it is the link that leads there, or back.
    if (!kind || pathname === location.pathname || (kind.pages.test(location.pathname) && leaving === (type === "traverse"))) return;
    for (const link of [pressed, ...document.querySelectorAll("a[href]")]) {
      if (link?.pathname !== pathname) continue;
      const moved = link.closest(kind.holds)?.querySelector(kind.moves);
      if (!moved || !seen(moved)) continue;
      for (const own of document.querySelectorAll(kind.own)) give(own, "none");
      give(moved, kind.name);
      return;
    }
  };

  // Back from one of them, nothing is drawn before the link to it is read. A sheet asks for this itself (slim.html).
  const from = left();
  if (document.head && !document.body && from && KINDS.some((one) => one.pages.test(new URL(from).pathname))) {
    const wait = Object.assign(document.createElement("link"), { rel: "expect", href: "#main" });
    wait.setAttribute("blocking", "render");
    document.head.append(wait);
  }

  addEventListener("pageswap", (event) => {
    try { sessionStorage.setItem(LEFT, location.pathname); } catch { /* Not kept: nothing comes back to its place. */ }
    meet(event.viewTransition, event.activation?.entry?.url, event.activation?.navigationType, true);
  });
  addEventListener("pagereveal", (event) => meet(event.viewTransition, left(), window.navigation?.activation?.navigationType, false));
})();
