// On the page of an address that leads nowhere, before lang.js goes to the same one in the visitor's language: what was
// asked for, kept in this tab only, for the search to start from (search.js).
try { sessionStorage.setItem("bivouac-lost", location.pathname); } catch { /* The field stays empty. */ }
// Two addresses that are not pages lead to one all the same, and lang.js is not to send them to a language's lost
// page instead (data-lost).
{
  // A homebrew had a feed of its own here until the end of 2026. Its sheet says where its releases are followed now.
  // To remove after June 2027, with its test: by then the readers that kept the address have seen it fail.
  const asked = location.pathname.replace(/^(.*\/app\/[^/]+\/)feed\.xml$/, "$1");
  // A regional variant has no sheets and no authors' pages of its own (site/README.md, "Weight"): their addresses in
  // its folder, where lang.js sends a visitor who chose it, lead to those of its closest language, which frame.js
  // shows in the variant. Which variants, and what each reads, is a setting of the build (SHARED in
  // tools/site_parts.py), which writes it on this script in the page: "fr-ca=fr es-419=es".
  const SHARED = Object.fromEntries((document.currentScript?.dataset.shared ?? "").split(" ").filter(Boolean).map((one) => one.split("=")));
  const read = asked.replace(/^(.*\/)([a-z]{2}-[a-z0-9]+)(\/(?:app|author)\/[^/]+\/(?:index\.html)?)$/,
    (all, before, folder, rest) => (Object.hasOwn(SHARED, folder) ? `${before}${SHARED[folder]}${rest}` : all));
  // The Steam Deck's plugins were companions until the end of 2026, with a page for each purpose and a line there for each
  // (companions/deck/<purpose>/#<id>). Their addresses lead to their sheets and to the console's list. Three took a new id,
  // a homebrew having the same. To remove after June 2027, with its test.
  const moved = read.match(/^(.*\/)companions\/deck\/(?:([a-z]+)\/)?(?:index\.html)?$/);
  let target = read + location.search + location.hash;
  if (moved) {
    const named = /^#[a-z0-9-]+$/.test(location.hash) && moved[2] ? location.hash.slice(1) : "";
    const id = ["nimbus", "prysm", "switchdeck"].includes(named) ? `${named}-deck` : named;
    target = id ? `${moved[1]}app/${id}/` : `${moved[1]}apps/deck/${moved[2] ? `?category=${moved[2]}` : ""}`;
  }
  if (read !== location.pathname || moved) {
    document.documentElement.removeAttribute("data-lost");
    location.replace(target);
  }
}
