// The comments of a sheet (site/README.md, "Comments"): giscus's frame on the discussion titled app/<id>, built here
// so that no script of another site runs in the page. It is asked for when it comes near the screen. What giscus's
// own client.js does for it is done here: its height, the session GitHub gave, how many messages there are.
(() => {
  "use strict";
  const GISCUS = "https://giscus.app", SESSION = "giscus-session";
  const assets = new URL(".", document.currentScript.src);
  const framed = { "en-US": "en", "es-419": "es", "fr-CA": "fr", "pt-BR": "pt", "zh-Hans": "zh-CN", "zh-Hant": "zh-TW" };
  const session = () => {
    try { return JSON.parse(localStorage.getItem(SESSION)) || ""; } catch { return ""; }
  };
  let started = false;
  const start = () => {
    const place = document.querySelector("#comments .talk");
    // A sheet read from the copy kept for no internet (offline.js) has no one to ask.
    if (!place || started || document.body.dataset.kept) return;
    started = true;
    const { term, repo, category, name, owner, count, none, down } = place.dataset;
    const gist = document.querySelector("#comments [data-talk-count]");
    const lang = framed[document.documentElement.lang] ?? document.documentElement.lang;
    const back = location.origin + location.pathname;
    const source = () => `${GISCUS}${lang === "en" ? "" : `/${lang}`}/widget?${new URLSearchParams({
      origin: `${back}#comments`, session: session(), theme: new URL(`talk/${owner}.css`, assets).href, reactionsEnabled: "1", emitMetadata: "1",
      inputPosition: "bottom", repo: "boreale-labs/Bivouac", repoId: repo, category: name, categoryId: category, strict: "1", term,
      description: document.querySelector('meta[property="og:description"]')?.content ?? "", backLink: document.querySelector('link[rel="canonical"]')?.href ?? back,
    })}`;
    const frame = Object.assign(document.createElement("iframe"), { title: document.querySelector("#comments h2").textContent, loading: "lazy", allow: "clipboard-write", scrolling: "no" });
    addEventListener("message", ({ origin, source: from, data }) => {
      if (origin !== GISCUS || from !== frame.contentWindow || !data?.giscus) return;
      const { resizeHeight, signOut, error, discussion } = data.giscus;
      place.classList.add("talk-here");
      clearTimeout(late);
      if (resizeHeight) frame.style.height = `${resizeHeight}px`;
      if (discussion) gist.textContent = count.replace("{n}", (discussion.totalCommentCount + discussion.totalReplyCount).toLocaleString(lang));
      if (error?.includes("Discussion not found")) gist.textContent = none;
      // A session that no longer opens anything: without it, reading goes on.
      if (signOut || (session() && /Bad credentials|Invalid state value|State has expired/.test(error ?? ""))) {
        localStorage.removeItem(SESSION);
        frame.src = source();
      }
    });
    let late = 0;
    // Nothing heard from it, a blocker or no network: said, with the way to GitHub under it.
    new IntersectionObserver((seen, watch) => {
      if (!seen.some((one) => one.isIntersecting)) return;
      watch.disconnect();
      late = setTimeout(() => place.insertAdjacentElement("afterbegin", Object.assign(document.createElement("p"), { className: "talk-down", textContent: down })), 12000);
    }, { rootMargin: "400px" }).observe(place);
    frame.src = source();
    place.append(frame);
    addEventListener("message", ({ origin }) => { if (origin === GISCUS) place.querySelector(".talk-down")?.remove(); });
  };
  window.talk = start;
  start();
})();
