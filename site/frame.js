// What every page of a homebrew or of an author has around it (site/README.md, "Weight"):
// the header, then, called a second time at the end, the footer, the scripts and the counter. One file
// for each language, kept by the browser, rather than the same menus in each page.
(() => {
  "use strict";
  const own = {{frame}};
  // Back from GitHub after signing in to write a comment (talk.js): the session is kept and leaves the address before
  // anything reads it, the counter first.
  const given = new URL(location.href).searchParams.get("giscus");
  if (given) {
    try { localStorage.setItem("giscus-session", JSON.stringify(given)); } catch { /* Signed in for nothing: reading goes on. */ }
    const clean = new URL(location.href);
    clean.searchParams.delete("giscus");
    history.replaceState(history.state, "", clean);
  }
  const { body, currentScript: here, documentElement } = document;
  const home = here.getAttribute("src").replace(/frame\.js$/, "");
  const root = own.folder ? (home.endsWith(`/${own.folder}`) ? home.slice(0, -own.folder.length) : `${home}../`) : home;
  // A regional variant has no sheets of its own (site/README.md, "Weight"): its visitor reads those of the closest
  // language, around which that language's frame.js puts the variant's instead of itself, both times. The visitor is
  // one who chose the variant in the menu (lang.js keeps it) or, with nothing chosen, whose browser asks for it first.
  if (own.near) {
    const taken = () => {
      let chosen = null;
      try { chosen = localStorage.getItem("boreale-lang"); } catch { /* Nothing kept: the browser's. */ }
      if (chosen) return `${chosen}/` === own.near.folder;
      const tag = (navigator.languages ?? [navigator.language ?? ""]).map((one) => String(one).toLowerCase()).find((one) => one.split("-")[0] === own.data.lang);
      return Boolean(tag) && new RegExp(own.near.is).test(tag);
    };
    if (body.dataset.near ?? (body.dataset.near = taken() ? own.near.folder : "")) {
      document.write(`<script src="${root}${body.dataset.near}frame.js"></script>`);
      return;
    }
  }
  // Where the page is: its language's folder, the variant's own for one that reads another's.
  const sheets = own.sheets === own.folder ? home : `${root}${own.sheets}`;
  const path = location.pathname.slice(new URL(sheets, location.href).pathname.length).replace(/index\.html$/, "");
  const place = (html) => here.insertAdjacentHTML("afterend", html.replaceAll("@root@", root).replaceAll("@path@", () => encodeURI(decodeURI(path)).replace(/["<>&]/g, "")));
  if (!body.dataset.home) {
    documentElement.classList.add("js");
    Object.assign(body.dataset, own.data, { root, home, sheets });
    if (sheets !== home) documentElement.lang = own.data.lang;
    place(own.header);
    document.head.insertAdjacentHTML("beforeend", own.head.replaceAll("@root@", root));
    const read = (address) => fetch(address).then((answer) => (answer.ok ? answer : Promise.reject(new Error(address))));
    // A .gz file comes as it is; opened already, should a server have done it.
    const opened = async (answer) => {
      const data = new Uint8Array(await answer.arrayBuffer());
      if (data[0] !== 0x1f) return new TextDecoder().decode(data);
      if (window.DecompressionStream) return new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
      return new TextDecoder().decode((await import(new URL(`${root}assets/inflate.js`, location.href))).gunzip(data));
    };
    window.sheet = Promise.all([read(`${root}${path}sheet.json.gz`).then(opened).then(JSON.parse), read(`${home}words.json`).then((answer) => answer.json())]);
    window.sheet.catch(() => {});
    return;
  }
  for (const one of document.querySelectorAll("[data-draw]")) one.insertAdjacentHTML("afterbegin", own.drawn[one.dataset.draw] ?? "");
  place(own.footer);
  // Written as the page is read, or the counter would come too late to show its choice in the footer. A sheet out of
  // the copy without internet (offline.js) is not a visit.
  if (!body.dataset.kept) document.write(own.audience.replaceAll("@root@", root));
  for (const name of own.scripts) {
    const script = document.createElement("script");
    script.src = `${root}assets/${name}`;
    script.async = false;
    document.head.append(script);
  }
})();
