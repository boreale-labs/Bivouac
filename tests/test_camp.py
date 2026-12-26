"""The camp taken along (site/README.md, "Without internet"): its link (site/assets/camp-link.js), its QR code
(site/assets/qr.js), the copy read without internet (site/sw.js), all run by Node.js, and what the build gives them."""
import hashlib
import json
import re
import shutil
import subprocess
import unittest

from tests.test_site import LIBRARY, ROOT, Building, app

NODE = shutil.which("node")
SITE = ROOT / "site"
ASSETS = SITE / "assets"
LINK = """
const { camps, written, pasted, waiting } = await import(asked.module);
const consoles = ["switch", "ps5"];
tell({ camps: asked.texts.map((text) => written(camps(text, consoles))), pasted: asked.texts.map((text) => pasted(text, consoles)), waiting: asked.texts.map(waiting) });
"""
CODE = """
const { squares, path } = await import(asked.module);
tell(asked.texts.map((text) => { const code = squares(text); return code && { lines: code.map((line) => line.join("")), side: path(code).side }; }));
"""
# The worker, with a browser made up around it: what is kept, and a site that answers, fails, is gone or has moved.
WORKER = """
const { runInNewContext } = await import("node:vm");
const root = "https://old.example.org/Bivouac/";
const visit = async ({ path, site, kept, mode = "navigate", said = null }) => {
  const whole = (name) => (name.startsWith("https://") ? name : root + name);
  const held = new Map(Object.entries(kept).map(([name, text]) => [whole(name), text]));
  const asks = [];
  const found = (address) => (held.has(address) ? new Response(held.get(address)) : undefined);
  const heard = {};
  const page = {
    URL, Map, Set, Promise, JSON, Error, encodeURIComponent, Response, location: { href: `${root}sw.js`, origin: new URL(root).origin, protocol: "https:" }, clients: {}, skipWaiting() {},
    setTimeout: (done) => { if (site === "silent") done(); },
    caches: { match: async (address) => found(address), open: async () => ({ put: async (address, answer) => held.set(address, await answer.text()) }) },
    addEventListener: (name, does) => { heard[name] = does; },
    fetch: async (request, { cache } = {}) => {
      const asked = request.url ?? request.href ?? request;
      asks.push(asked.startsWith(root) ? asked.slice(root.length) : asked);
      if (site === "just seen" && cache !== "no-cache" && request.url?.endsWith("/camp/")) return new Response("the browser's");
      if (site === "gone" || site === "just seen") throw new TypeError("no internet");
      if (site === "silent") return new Promise(() => {});
      if (site === "moved") return request.url ? { type: "opaqueredirect", status: 0 } : { redirected: true, url: "https://new.example.org/api/1/versions.json" };
      return new Response("the site's", { status: site });
    },
  };
  runInNewContext(asked.worker, page);
  let answer;
  if (said) {
    let done;
    heard.message({ data: said, waitUntil: (work) => { done = work; } });
    await done;
    return { asks, held: [...held.keys()].filter((address) => !address.startsWith(root)) };
  }
  heard.fetch({ request: { url: whole(path), method: "GET", mode }, clientId: "one", resultingClientId: "one", respondWith: (made) => { answer = made; } });
  try { answer = await answer; } catch (error) { return { failed: true }; }
  return { left: answer === undefined, to: answer?.headers?.get("location") ?? null, body: answer?.text && !answer.headers.get("location") ? await answer.text() : null, asks, kept: JSON.parse(held.get(root + "kept.json") ?? "null") };
};
tell(await Promise.all(asked.visits.map(visit)));
"""
FRAME = """
const { readFileSync } = await import("node:fs");
const asked = JSON.parse(readFileSync(0));
const tell = (value) => console.log(JSON.stringify(value));
"""
PLACES = """
const { MOST, places } = await import(asked.module);
tell(asked.many.map((many) => ({ most: MOST, rows: places(many) })));
"""
# The first characters of the SHA-256 of a code's squares, one line of 0 and 1 for each line. The same squares, one for
# one, as the Python package "qrcode" 8 makes for that text, version, correction and mask.
CAMP = "https://bivouac.example.org/camp/#switch="
CODES = {
    "a": (1, "e8ab680854e4019c"),
    "https://example.org/": (2, "b4d9d79e77bb5c3b"),
    CAMP + "lamp": (3, "020ed903c7bee8ec"),
    CAMP + ",".join(f"homebrew-{at}" for at in range(5)): (5, "76519a7f70069136"),
    CAMP + ",".join(f"homebrew-{at}" for at in range(9)): (7, "304dc7b9c5a2463a"),
    CAMP + ",".join(f"homebrew-{at}" for at in range(30)): (13, "e716f666dfc38157"),
    CAMP + ",".join(f"homebrew-{at}" for at in range(94)): (24, "57d1dc57e0ebf9b7"),
}


class Running(unittest.TestCase):
    def run_node(self, script: str, **asked):
        ran = subprocess.run([NODE, "--input-type=module", "-e", FRAME + script], input=json.dumps(asked), capture_output=True, text=True, check=False)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)


@unittest.skipUnless(NODE, "Node.js is not installed")
class Link(Running):
    def look(self, *texts) -> dict:
        return self.run_node(LINK, module=(ASSETS / "camp-link.js").as_uri(), texts=texts)

    def test_what_a_link_holds(self):
        found = self.look("#switch=lamp,torch,lamp&ps5=moth", "#wii=lamp&switch=<b>,../x,torch&switch=kite", "", "#top", "#switch=", "#moved=1&away=app/lamp/&to=192.168.1.2:8080/abcdefgh&ps5=moth")
        self.assertEqual(found["camps"], ["switch=lamp,torch&ps5=moth", "switch=torch,kite", "", "", "", "ps5=moth"])

    def test_what_is_pasted(self):
        found = self.look(" https://bivouac.example.org/fr/camp/#switch=lamp ", "switch=lamp,torch", "https://bivouac.example.org/camp/", "lamp")
        self.assertEqual(found["pasted"], ["switch=lamp", "switch=lamp,torch", "", ""])

    def test_a_camp_only_goes_to_the_visitors_own_network(self):
        good = {"192.168.1.20:8080/k7Qm2xWd": "http://192.168.1.20:8080/k7Qm2xWd", "10.0.0.5:65535/abc_DEF-1234": "http://10.0.0.5:65535/abc_DEF-1234", "172.31.0.9:1024/abcdefgh": "http://172.31.0.9:1024/abcdefgh"}
        found = self.look(*(f"#to={one}" for one in good))
        self.assertEqual([one["address"] for one in found["waiting"]], list(good.values()))
        self.assertEqual(found["waiting"][0]["host"], "192.168.1.20")
        bad = ["8.8.8.8:8080/abcdefgh", "172.32.0.1:8080/abcdefgh", "192.168.1.256:8080/abcdefgh", "192.168.01.2:8080/abcdefgh", "192.168.1.2:80/abcdefgh", "192.168.1.2:70000/abcdefgh",
               "192.168.1.2:8080/short", "192.168.1.2:8080/abcdefgh/../x", "192.168.1.2:8080/abcdefgh?x=1", "192.168.1.2@example.org:8080/abcdefgh", "example.org:8080/abcdefgh", "http://192.168.1.2:8080/abcdefgh", ""]
        self.assertEqual(self.look(*(f"#to={one}" for one in bad), "#switch=lamp")["waiting"], [None] * (len(bad) + 1))


@unittest.skipUnless(NODE, "Node.js is not installed")
class Code(Running):
    def test_a_postcard_has_room_for_every_tent(self):
        many = [1, 3, 5, 6, 9, 12, 60]
        for number, made in zip(many, self.run_node(PLACES, module=(ASSETS / "postcard.js").as_uri(), many=many)):
            tents = [tent for row in made["rows"] for tent in row]
            self.assertEqual([tent["at"] for tent in tents], list(range(min(number, made["most"]))))
            for row in made["rows"]:
                self.assertGreater(row[0]["x"] - row[0]["cell"] / 2, 34)
                self.assertLess(row[-1]["x"] + row[-1]["cell"] / 2, 1500 - 34)
                self.assertTrue(all(tent["wide"] <= tent["cell"] for tent in row))

    def test_the_squares_are_those_of_another_encoder(self):
        for (text, (version, digest)), made in zip(CODES.items(), self.run_node(CODE, module=(ASSETS / "qr.js").as_uri(), texts=list(CODES))):
            side = version * 4 + 17
            self.assertEqual((len(made["lines"]), made["side"]), (side, side + 8), text)
            self.assertEqual(hashlib.sha256("\n".join(made["lines"]).encode()).hexdigest()[:16], digest, text)

    def test_a_camp_too_large_for_a_code_says_so(self):
        last, over = self.run_node(CODE, module=(ASSETS / "qr.js").as_uri(), texts=["a" * 1273, "a" * 1274])
        self.assertEqual((len(last["lines"]), over), (117, None))


@unittest.skipUnless(NODE, "Node.js is not installed")
class Worker(Running):
    CAMP = {"schema": 1, "home": "https://old.example.org/Bivouac/fr/", "link": "switch=lamp"}
    KEPT = {"kept.json": json.dumps(CAMP), "fr/camp/": "the camp", "fr/app/lamp/": "a sheet", "assets/site.css": "the look"}
    PICTURES = "https://assets.bivouac.boreale.dev/pictures/"

    def visit(self, path: str, site, kept=None, **more) -> dict:
        (found,) = self.run_node(WORKER, worker=(SITE / "sw.js").read_text(encoding="utf-8"), visits=[{"path": path, "site": site, "kept": self.KEPT if kept is None else kept, **more}])
        return found

    def test_the_site_comes_first(self):
        self.assertEqual(self.visit("fr/camp/", 200)["body"], "the site's")
        self.assertEqual(self.visit("fr/app/lamp/", 404)["body"], "the site's")

    def test_the_copy_when_the_site_is_out_of_reach(self):
        for site in ("gone", "just seen", "silent", 503):
            self.assertEqual(self.visit("fr/camp/", site)["body"], "the camp", site)
        self.assertEqual(self.visit("fr/app/lamp/?from=camp", "gone")["body"], "a sheet")
        self.assertEqual(self.visit("assets/site.css", "gone", mode="no-cors")["body"], "the look")

    def test_what_is_not_kept_leads_to_the_camp(self):
        self.assertEqual(self.visit("fr/app/torch/", "gone")["to"], "https://old.example.org/Bivouac/fr/camp/#away=fr%2Fapp%2Ftorch%2F")
        self.assertEqual(self.visit("de/camp/", "gone")["to"], "https://old.example.org/Bivouac/fr/camp/")

    def test_without_a_copy_the_browser_says_it(self):
        self.assertTrue(self.visit("fr/camp/", "gone", {})["failed"])
        self.assertTrue(self.visit("fr/camp/", "gone", {"kept.json": json.dumps({**self.CAMP, "schema": 2})})["failed"])

    def test_only_what_the_page_asks_for_is_asked_for(self):
        self.assertEqual(self.visit("fr/app/torch/", 200)["asks"], ["fr/app/torch/"])
        self.assertTrue(self.visit("apps/switch/rows.json", 200, mode="cors")["left"])
        self.assertTrue(self.visit("https://other.example.org/pictures/lamp/icon.webp", 200, mode="no-cors")["left"])

    def test_an_icon_is_served_apart_and_read_from_the_copy(self):
        icon = f"{self.PICTURES}lamp/icon.webp"
        kept = {**self.KEPT, icon: "the icon"}
        self.assertEqual(self.visit(icon, 200, kept, mode="no-cors")["body"], "the site's")
        for mode in ("no-cors", "cors"):  # a page shows it, the postcard draws it
            self.assertEqual(self.visit(icon, "gone", kept, mode=mode)["body"], "the icon", mode)
        self.assertTrue(self.visit(icon, "gone", mode="no-cors")["failed"])

    def test_only_the_icons_of_the_camp_are_kept(self):
        mine, other = f"{self.PICTURES}lamp/icon.webp", f"{self.PICTURES}torch/icon.webp"
        kept = {**self.KEPT, "kept.json": json.dumps({**self.CAMP, "keys": ["lamp@switch"]})}
        said = {"keep": [mine, other, "https://other.example.org/pictures/lamp/icon.webp", f"{self.CAMP['home']}camp/", 3]}
        found = self.visit("", 200, kept, said=said)
        self.assertEqual((found["asks"], found["held"]), ([mine], [mine]))
        self.assertEqual(self.visit("", "gone", kept, said=said)["held"], [])
        self.assertEqual(self.visit("", 404, kept, said=said)["held"], [])
        for nothing in ({"keep": mine}, {}, None, "keep"):
            self.assertEqual(self.visit("", 200, kept, said={"keep": [mine]} if nothing is None else nothing)["held"], [mine] if nothing is None else [])
        self.assertEqual(self.visit("", 200, {}, said=said)["held"], [])

    def test_the_camp_follows_the_site_to_its_new_address(self):
        found = self.visit("fr/how/", "moved")
        self.assertEqual(found["to"], "https://new.example.org/fr/camp/#switch=lamp&moved=1")
        self.assertTrue(found["kept"]["moved"])
        gone = {**self.KEPT, "kept.json": json.dumps({**self.CAMP, "moved": True})}
        self.assertIsNone(self.visit("fr/how/", "moved", gone)["to"])
        self.assertEqual(self.visit("fr/camp/", "moved", gone)["to"], "https://new.example.org/fr/camp/#switch=lamp&moved=1")


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Page(Building):
    def test_each_text_the_scripts_ask_for_is_given(self):
        import camp_page
        import quality
        for name, given in (("camp.js", camp_page.WORDS), ("carry.js", camp_page.CARRY)):
            asked = set(re.findall(r"\bwords\.([a-z]+_[a-z_]+|copied)", (ASSETS / name).read_text(encoding="utf-8")))
            self.assertEqual(asked - set(given), set(), name)
        self.assertLessEqual({f"risk_{kind}" for kind in quality.RISKS}, set(camp_page.WORDS))

    def test_what_the_copy_keeps_is_in_the_site(self):
        import build_site
        out = self.build(app())
        named = re.search(r"const MORE = (\[.*?\]);", (ASSETS / "offline.js").read_text(encoding="utf-8"))[1]
        both = [f"assets/landscape/{one}{small}.webp" for one in ("night", "dawn") for small in ("", "-phone")]
        for path in ["sw.js", "api/1/versions.json", "api/1/changes.json", *json.loads(named), *both]:
            self.assertTrue((out / path).is_file(), path)
        for language in build_site.CODES:
            home = out / ("" if language == "en-US" else language.lower())
            for path in ("frame.js", "words.json", "texts.json", "risks.json", "camp.webmanifest"):
                self.assertTrue((home / path).is_file(), f"{language}: {path}")
            # The mark of a copy goes before the first of these (offline.js), on the camp's page and on a sheet.
            # A variant with no sheets of its own keeps its closest language's, and that language's frame.js with its own.
            sheets = out / build_site.folder(build_site.SHARED.get(language, language))
            for page in (home / "camp", sheets / "app/lamp"):
                self.assertEqual((page / "index.html").read_text(encoding="utf-8").count("<body "), 1, f"{language}: {page}")
        self.assertIn("whole(`${sheets}frame.js`)", (ASSETS / "offline.js").read_text(encoding="utf-8"))

    def test_the_camp_as_an_app(self):
        out = self.build(app())
        for folder, root in (("", "./"), ("fr", "../")):
            made = json.loads((out / folder / "camp.webmanifest").read_text(encoding="utf-8"))
            self.assertEqual((made["start_url"], made["scope"]), ("camp/", root))
            for icon in made["icons"]:
                self.assertTrue((out / folder / icon["src"]).is_file(), icon["src"])
        self.assertIn('<link rel="manifest" href="../camp.webmanifest">', (out / "fr" / "camp" / "index.html").read_text(encoding="utf-8"))

    def test_the_risks_go_with_the_camp(self):
        risk = {"kind": "brick", "what": "It can break the console", "protect": "Make a backup", "date": "2026-12-20", "quote": "It can", "source": "https://github.com/example/lamp"}
        out = self.build(app(risks=[risk, {"kind": "crash", "read": True, "what": "Read in the file", "protect": "Wait", "date": "2026-12-20", "quote": "It can", "source": "https://github.com/example/lamp"}]), app("torch"))
        self.assertEqual(json.loads((out / "risks.json").read_text(encoding="utf-8")), {"schema": 1, "risks": {"lamp": [["It can break the console.", "Make a backup."]]}})


if __name__ == "__main__":
    unittest.main()
