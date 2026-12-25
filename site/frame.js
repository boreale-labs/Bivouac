// What every page of a homebrew or of an author has around it (site/README.md, "Weight"):
// the header, then, called a second time at the end, the footer and the scripts. One file
// for each language, kept by the browser, rather than the same menus in each page.
(() => {
  "use strict";
  const own = {{frame}};
  const { body, currentScript: here, documentElement } = document;
  const home = here.getAttribute("src").replace(/frame\.js$/, "");
  const root = own.folder ? `${home}../` : home;
  const path = location.pathname.slice(new URL(home, location.href).pathname.length).replace(/index\.html$/, "");
  const place = (html) => here.insertAdjacentHTML("afterend", html.replaceAll("@root@", root).replaceAll("@path@", () => encodeURI(decodeURI(path)).replace(/["<>&]/g, "")));
  if (!body.dataset.home) {
    documentElement.classList.add("js");
    Object.assign(body.dataset, own.data, { root, home });
    place(own.header);
    const read = (address) => fetch(address).then((answer) => (answer.ok ? answer.json() : Promise.reject(new Error(address))));
    if (body.dataset.page === "sheet") {
      window.sheet = Promise.all([read(`${root}${path}sheet.json`), read(`${home}words.json`)]);
      window.sheet.catch(() => {});
    }
    return;
  }
  for (const one of document.querySelectorAll("[data-draw]")) one.insertAdjacentHTML("afterbegin", own.drawn[one.dataset.draw] ?? "");
  place(own.footer);
  for (const name of own.scripts) {
    const script = document.createElement("script");
    script.src = `${root}assets/${name}`;
    script.async = false;
    document.head.append(script);
  }
})();
