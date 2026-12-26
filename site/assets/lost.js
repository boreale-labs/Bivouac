// On the page of an address that leads nowhere, before lang.js goes to the same one in the visitor's language: what was
// asked for, kept in this tab only, for the search to start from (search.js).
try { sessionStorage.setItem("bivouac-lost", location.pathname); } catch { /* The field stays empty. */ }
