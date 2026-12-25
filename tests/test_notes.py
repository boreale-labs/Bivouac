import unittest

import tests.builders  # noqa: F401  (tools/ on the path)

import notes


def plain(markdown):
    return notes.plain(notes.blocks(markdown))


class Notes(unittest.TestCase):
    def test_markdown_becomes_plain_text(self):
        self.assertEqual(plain("## What's new\r\n\r\n* **Faster** `copy`\r\n- [x] see [the doc](https://example.org/a)\r\n***\r\n"),
                         "What's new\n\u2022 Faster copy\n\u2022 see the doc")

    def test_no_link_picture_code_nor_address_is_kept(self):
        text = plain("Hi ![shot](https://example.org/a.png) <img src='x'>\n```sh\ncurl https://example.org\n```\n"
                           "Get it at https://example.org/x or write to someone@example.org\n**Full Changelog**: https://example.org/compare")
        self.assertEqual(text, "Hi\nGet it at or write to")

    def test_a_contribution_keeps_its_title(self):
        self.assertEqual(plain("* Fix the lamp by @someone in https://example.org/pull/3"), "\u2022 Fix the lamp")

    def test_the_credits_go_with_their_links(self):
        self.assertEqual(plain("- Faster lamp. ([#3](https://example.org/3), @someone)\n- Dimmer (thanks @other)\n- Off (#4)"),
                         "\u2022 Faster lamp.\n\u2022 Dimmer\n\u2022 Off")

    def test_a_table_is_a_list_of_its_rows(self):
        self.assertEqual(plain("| For | Download |\n|---|:--|\n| Windows | `a.exe` or `b|c` |\n| Mac | |\n\nEnd | of it"),
                         "\u2022 Windows \u00b7 a.exe or b|c\n\u2022 Mac\nEnd | of it")

    def test_a_name_with_underscores_stays(self):
        self.assertEqual(plain("ldn_mitm and sys_clk, 2 * 3 * 4"), "ldn_mitm and sys_clk, 2 * 3 * 4")

    def test_a_long_text_is_cut_at_a_line(self):
        text = plain("\n".join(f"- line {n} " + "x" * 40 for n in range(60)))
        self.assertLessEqual(len(text), notes.LONGEST + 1)
        self.assertTrue(text.endswith("x\n\u2026"))
        self.assertLessEqual(len(plain("word " * 900)), notes.LONGEST)

    def spans(self, markdown):
        return [[(span["text"], span.get("style")) for span in block["spans"]] for block in notes.blocks(markdown)]

    def test_bold_and_code_are_pieces(self):
        self.assertEqual(self.spans("Now **much `faster` than** before"),
                         [[("Now ", None), ("much ", "strong"), ("faster", "code"), (" than", "strong"), (" before", None)]])
        self.assertEqual(plain("**Fixed `a` and `b`.**"), "Fixed a and b.")

    def test_code_keeps_what_looks_like_a_tag_but_no_address(self):
        self.assertEqual(self.spans("- `copy <from> <to>`: copies"), [[("copy <from> <to>", "code"), (": copies", None)]])
        self.assertEqual(plain("Run `curl https://example.org/x now`"), "Run curl now")

    def test_a_mark_with_no_end_goes(self):
        self.assertEqual(plain("**Keep this\n\nand** that, `too"), "Keep this\nand that, `too")

    def test_lines_cut_by_an_editor_are_put_together(self):
        long = "Asks when a file you upload has the same name as another: **Keep"
        self.assertEqual(plain(f"- {long}\n  duplicate** or not"), "\u2022 " + long.replace("**", "") + " duplicate or not")
        self.assertEqual(plain(f"{long}\nduplicate**"), long.replace("**", "") + " duplicate")
        self.assertEqual(plain("Short\nlines"), "Short\nlines")

    def test_kinds(self):
        found = notes.blocks("# New #\n1. One\n   - Two\n2) Three\n\nEnd")
        self.assertEqual([(block["kind"], block.get("number")) for block in found],
                         [("title", None), ("step", 1), ("point", None), ("step", 2), ("text", None)])
        self.assertEqual(notes.plain(found), "New\n1. One\n\u2022 Two\n2. Three\nEnd")

    def test_control_characters_are_dropped(self):
        self.assertEqual(self.spans("a\x01b\x000\x00 &#1;c"), [[("ab0 c", None)]])

    def test_nothing_to_show(self):
        for text in (None, "", "![a](https://example.org/a.png)", "Now installs sigpatches\n- more", "Fixed XCI installs"):
            self.assertIsNone(plain(text))


if __name__ == "__main__":
    unittest.main()
