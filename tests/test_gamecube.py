import struct
import unittest

from tests.builders import archive, dol, elf

import gamecube
import issues
import sheets

PICTURE = b"\x89PNG and the rest"


def gci(blocks=1, maker=b"DOLX00") -> bytes:
    """A file of a memory card: what it says of itself, then the blocks it says it fills."""
    head = bytearray(gamecube.GCI_HEADER)
    head[:6], head[6] = maker, 0xFF
    struct.pack_into(">H", head, 0x38, blocks)
    return bytes(head) + bytes(blocks * gamecube.BLOCK)


def disc() -> bytes:
    return b"GLMP01" + bytes(gamecube.DISC_AT - 6) + gamecube.DISC + bytes(64)


class Read(unittest.TestCase):
    def test_a_program_is_a_dol_or_an_elf(self):
        self.assertEqual([gamecube.read(data, "cube") for data in (dol(), elf())], [("cube", None)] * 2)
        for data in (dol(address=0x1000), elf(machine=40), bytes(0x200), b"DOL"):
            self.assertEqual(gamecube.read(data, "cube"), (None, None))

    def test_a_file_for_a_memory_card_fills_the_blocks_it_says(self):
        self.assertEqual(gamecube.read(gci(), "gci"), ("gci", None))
        self.assertEqual(gamecube.read(gci(3), "gci"), ("gci", None))
        for data in (gci() + b"\0", gci()[:-1], gci(maker=b"\0\0\0\0\0\0"), bytes(gamecube.GCI_HEADER + gamecube.BLOCK)):
            self.assertEqual(gamecube.read(data, "gci"), (None, None))

    def test_a_disc_says_which_console_it_is_for(self):
        self.assertEqual(gamecube.read(disc(), "iso"), ("iso", None))
        self.assertEqual(gamecube.read(bytes(0x8000) + b"\x01CD001" + bytes(64), "iso"), (None, None))

    def test_an_archive_gives_the_kind_its_sheet_says(self):
        both = archive({"boot/lamp.dol": dol(), "lamp.gci": gci(), "README.md": b"Lamp"})
        self.assertEqual(gamecube.read(both, "gci"), ("gci", None))
        self.assertEqual(gamecube.read(both, "cube"), ("cube", None))
        self.assertEqual(gamecube.read(archive({"lamp.dol": dol()}), "gci"), ("cube", None))      # what it holds, not what was said
        self.assertEqual(gamecube.read(archive({"README.md": b"Lamp"}), "cube"), (None, None))

    def test_a_program_takes_the_icon_beside_it(self):
        held = archive({"apps/lamp/boot.dol": dol(), "apps/lamp/icon.png": PICTURE, "other/icon.png": PICTURE[::-1]})
        self.assertEqual(gamecube.read(held, "cube"), ("cube", PICTURE))

    def test_an_archive_in_an_archive_is_opened_once(self):
        inside = archive({"lamp.dol": dol()})
        self.assertEqual(gamecube.read(archive({"lamp.zip": inside}), "cube"), ("cube", None))
        self.assertEqual(gamecube.read(archive({"more.zip": archive({"lamp.zip": inside})}), "cube"), (None, None))


class Sheets(unittest.TestCase):
    def test_the_console_has_its_family_and_its_kinds(self):
        self.assertIn("gamecube", sheets.FAMILIES["nintendo"])
        self.assertEqual(sheets.KINDS["gamecube"], ("cube", "gci", "iso", "data"))

    def test_a_proposal_names_it(self):
        self.assertEqual(issues.ASKED["Nintendo GameCube"], ["gamecube"])


if __name__ == "__main__":
    unittest.main()
