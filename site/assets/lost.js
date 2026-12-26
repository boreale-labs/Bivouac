// On the page of an address that leads nowhere, before lang.js goes to the same one in the visitor's language: what was
// asked for, kept in this tab only, for the search to start from (search.js).
try { sessionStorage.setItem("bivouac-lost", location.pathname); } catch { /* The field stays empty. */ }
// A homebrew had a feed of its own here until the end of 2026. Its sheet says where its releases are followed now:
// that is where the address leads, and lang.js is not to send it to a language's lost page instead (data-lost).
// To remove after June 2027, with its test: by then the readers that kept the address have seen it fail.
{
  const sheet = /^(.*\/app\/[^/]+\/)feed\.xml$/.exec(location.pathname);
  if (sheet) {
    document.documentElement.removeAttribute("data-lost");
    location.replace(sheet[1]);
  }
}
