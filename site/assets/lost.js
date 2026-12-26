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
  // shows in the variant. The same variants as SHARED in tools/site_parts.py: a test says so.
  const SHARED = { "fr-ca": "fr", "es-419": "es" };
  const read = asked.replace(/^(.*\/)([a-z]{2}-[a-z0-9]+)(\/(?:app|author)\/[^/]+\/(?:index\.html)?)$/,
    (all, before, folder, rest) => (Object.hasOwn(SHARED, folder) ? `${before}${SHARED[folder]}${rest}` : all));
  if (read !== location.pathname) {
    document.documentElement.removeAttribute("data-lost");
    location.replace(read + location.search + location.hash);
  }
}
