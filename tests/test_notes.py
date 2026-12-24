import unittest

import tests.builders  # noqa: F401  (tools/ on the path)

import notes


class Notes(unittest.TestCase):
    def test_markdown_becomes_plain_text(self):
        self.assertEqual(notes.plain("## What's new\r\n\r\n* **Faster** `copy`\r\n- [x] see [the doc](https://example.org/a)\r\n***\r\n"),
                         "What's new\n\u2022 Faster copy\n\u2022 see the doc")

    def test_no_link_picture_code_nor_address_is_kept(self):
        text = notes.plain("Hi ![shot](https://example.org/a.png) <img src='x'>\n```sh\ncurl https://example.org\n```\n"
                           "Get it at https://example.org/x or write to someone@example.org\n**Full Changelog**: https://example.org/compare")
        self.assertEqual(text, "Hi\nGet it at or write to")

    def test_a_contribution_keeps_its_title(self):
        self.assertEqual(notes.plain("* Fix the lamp by @someone in https://example.org/pull/3"), "\u2022 Fix the lamp")

    def test_the_credits_go_with_their_links(self):
        self.assertEqual(notes.plain("- Faster lamp. ([#3](https://example.org/3), @someone)\n- Dimmer (thanks @other)\n- Off (#4)"),
                         "\u2022 Faster lamp.\n\u2022 Dimmer\n\u2022 Off")

    def test_a_name_with_underscores_stays(self):
        self.assertEqual(notes.plain("ldn_mitm and sys_clk, 2 * 3 * 4"), "ldn_mitm and sys_clk, 2 * 3 * 4")

    def test_a_long_text_is_cut_at_a_line(self):
        text = notes.plain("\n".join(f"- line {n} " + "x" * 40 for n in range(60)))
        self.assertLessEqual(len(text), notes.LONGEST + 1)
        self.assertTrue(text.endswith("x\n\u2026"))
        self.assertLessEqual(len(notes.plain("word " * 900)), notes.LONGEST)

    def test_nothing_to_show(self):
        for text in (None, "", "![a](https://example.org/a.png)", "Now installs sigpatches\n- more", "Fixed XCI installs"):
            self.assertIsNone(notes.plain(text))


if __name__ == "__main__":
    unittest.main()
