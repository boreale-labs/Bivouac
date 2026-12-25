// What every page of a homebrew or of an author has around it (site/README.md, "Weight"):
// the header, then, called a second time at the end, the footer, the scripts and the counter. One file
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
