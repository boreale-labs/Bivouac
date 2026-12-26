import struct
import unittest

from tests.builders import archive

import issues
import ps2
import sheets


def program(kind=2, machine=8) -> bytes:
    return b"\x7fELF\x01\x01" + bytes(10) + struct.pack("<HH", kind, machine) + bytes(40)


def disc(*names: bytes) -> bytes:
    """A disc image: its description at sector 16, which says where its root is, then the root's names."""
    data = bytearray(20 * ps2.SECTOR)
    at = 16 * ps2.SECTOR
    data[at:at + 6] = ps2.VOLUME
    struct.pack_into("<I4xI", data, at + ps2.ROOT + 2, 18, ps2.SECTOR)
    data[18 * ps2.SECTOR:18 * ps2.SECTOR + sum(map(len, names))] = b"".join(names)
    return bytes(data)


class Read(unittest.TestCase):
    def test_a_program_is_an_elf_for_its_processor(self):
        self.assertEqual(ps2.read(program(), "ee"), ("ee", None))
        for data in (program(machine=20), program(kind=0xFF80), b"\x7fELF\x02\x02" + bytes(60), b"\x7fELF\x01\x01", bytes(64)):
            self.assertEqual(ps2.read(data, "ee"), (None, None))

    def test_a_disc_names_its_program(self):
        self.assertEqual(ps2.read(disc(b"SYSTEM.CNF;1", b"LAMP.ELF;1"), "iso"), ("iso", None))
        self.assertEqual(ps2.read(disc(b"README.TXT;1"), "iso"), (None, None))          # a disc for another machine
        self.assertEqual(ps2.read(disc(b"SYSTEM.CNF;1")[:16 * ps2.SECTOR + 40], "iso"), (None, None))

    def test_an_archive_gives_the_kind_its_sheet_says(self):
        both = archive({"lamp/LAMP.ELF": program(), "lamp.iso": disc(b"SYSTEM.CNF;1"), "README.md": b"Lamp"})
        self.assertEqual(ps2.read(both, "iso"), ("iso", None))
        self.assertEqual(ps2.read(both, "ee"), ("ee", None))
        self.assertEqual(ps2.read(archive({"LAMP.ELF": program()}), "iso"), ("ee", None))        # what it holds, not what was said
        self.assertEqual(ps2.read(archive({"README.md": b"Lamp", "lamp.irx": program(kind=0xFF80)}), "ee"), (None, None))

    def test_an_archive_in_an_archive_is_opened_once(self):
        inside = archive({"LAMP.ELF": program()})
        self.assertEqual(ps2.read(archive({"lamp.zip": inside}), "ee"), ("ee", None))
        self.assertEqual(ps2.read(archive({"more.zip": archive({"lamp.zip": inside})}), "ee"), (None, None))


class Sheets(unittest.TestCase):
    def test_the_console_has_its_family_and_its_kinds(self):
        self.assertIn("ps2", sheets.FAMILIES["playstation"])
        self.assertEqual(sheets.KINDS["ps2"], ("ee", "iso", "data"))

    def test_a_proposal_names_it(self):
        self.assertEqual(issues.ASKED["PlayStation 2"], ["ps2"])


if __name__ == "__main__":
    unittest.main()
