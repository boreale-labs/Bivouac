"""The pictures served apart (tools/assets.py, docs/assets.md)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]
LIBRARY = (ROOT / "library" / "boreale-site" / "boreale_site").is_dir()
if LIBRARY:
    import assets
    import share

ICON = {"file": "pictures/lamp/icon.webp", "source": None, "hue": 40}
SHOT = {"file": "pictures/lamp/1.webp", "small": "pictures/lamp/1-small.webp", "source": "a.png", "width": 1120, "height": 630}


def app(name="lamp", **more) -> dict:
    return {"id": name, "name": name.title(), "summary": "A lamp", "category": "system",
            "repository": {"id": 1, "name": f"example/{name}", "url": f"https://github.com/example/{name}", "license": "MIT"},
            "files": [{"console": "switch", "status": "up-to-date"}], **more}


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Assets(unittest.TestCase):
    def data(self, *apps, files=(ICON["file"], SHOT["file"], SHOT["small"])) -> tuple:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data = Path(folder.name) / "data"
        data.mkdir()
        (data / "index.json").write_text(json.dumps({"schema": 1, "date": "2026-12-24", "apps": list(apps)}), encoding="utf-8")
        for path in files:
            (data / path).parent.mkdir(parents=True, exist_ok=True)
            (data / path).write_bytes(b"webp")
        return data, Path(folder.name) / "out"

    def lamp(self, **more) -> dict:
        return app(pictures={"icon": ICON, "shots": [SHOT]}, **more)

    def test_what_is_published_is_what_have_json_names(self):
        data, out = self.data(self.lamp(), app("torch"))
        held = assets.build(out, assets.read(data), data)
        self.assertEqual(held, json.loads((out / "have.json").read_text(encoding="utf-8")))
        self.assertEqual((held["schema"], held["date"]), (1, "2026-12-24"))
        self.assertEqual(held["pictures"], {"lamp": ["1-small.webp", "1.webp", "icon.webp"]})
        self.assertEqual(sorted(str(path.relative_to(out)) for path in (out / "pictures").rglob("*.webp")),
                         ["pictures/lamp/1-small.webp", "pictures/lamp/1.webp", "pictures/lamp/icon.webp"])
        # A shared link has its picture whether or not the homebrew has an icon; without Pillow, none is drawn.
        drawn = ["lamp", "torch"] if share.Image else []
        self.assertEqual(held["share"], drawn)
        self.assertEqual(sorted(path.name for path in (out / "share").glob("*.jpg")) if drawn else [], [f"{name}.jpg" for name in drawn])

    def test_a_picture_that_is_not_there_or_is_outside_its_folder_is_left_out(self):
        gone = {**SHOT, "file": "pictures/lamp/2.webp"}
        data, out = self.data(app(pictures={"icon": ICON, "shots": [SHOT, gone, {**SHOT, "file": "../secret.webp"}]}))
        held = assets.build(out, assets.read(data), data)
        self.assertEqual(held["pictures"], {"lamp": ["1-small.webp", "1.webp", "icon.webp"]})

    def test_the_stamp_changes_with_a_picture_and_with_what_a_shared_link_shows_only(self):
        data, _ = self.data(self.lamp())
        index = assets.read(data)
        said = lambda index: assets.stamp(index, assets.pictures(index, data), data)   # noqa: E731
        first = said(index)
        self.assertEqual(first, said(assets.read(data)))
        # The day and the stars change every day: nothing is published again for them.
        later = self.lamp()
        later["repository"]["stars"] = 12
        self.assertEqual(first, said({"schema": 1, "date": "2026-12-25", "apps": [later]}))
        self.assertNotEqual(first, said({"schema": 1, "date": "2026-12-24", "apps": [self.lamp(name="Lantern")]}))
        (data / ICON["file"]).write_bytes(b"another")
        self.assertNotEqual(first, said(assets.read(data)))

    def test_missing_is_what_the_data_has_and_have_json_does_not_name(self):
        data, out = self.data(self.lamp())
        index = assets.read(data)
        held = assets.build(out, index, data)
        self.assertEqual(assets.missing(held, index, data), [])
        self.assertEqual(assets.missing({**held, "pictures": {"lamp": ["icon.webp"]}}, index, data), ["pictures/lamp/1-small.webp", "pictures/lamp/1.webp"])
        # A field it does not know is passed over; no list, or a later schema, names nothing.
        self.assertEqual(assets.missing({**held, "later": {"any": 1}}, index, data), [])
        everything = ["pictures/lamp/icon.webp", "pictures/lamp/1-small.webp", "pictures/lamp/1.webp"]
        self.assertEqual(assets.missing({"schema": 1}, index, data), everything)
        self.assertEqual(assets.missing({**held, "schema": 2}, index, data), everything)
        # Asking leaves the index as it was.
        self.assertEqual(index, assets.read(data))


if __name__ == "__main__":
    unittest.main()
