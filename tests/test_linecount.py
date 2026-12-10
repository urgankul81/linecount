import unittest

from linecount import count_text, normalize_extension, parse_extensions


class CountTextTest(unittest.TestCase):
    def test_counts_code_comment_and_blank(self):
        stats = count_text("# header\n\nprint('x')  # inline\n")
        self.assertEqual((stats.code, stats.comment, stats.blank), (1, 1, 1))

    def test_indented_comment(self):
        stats = count_text("    # note\nvalue = 1\n")
        self.assertEqual((stats.code, stats.comment), (1, 1))


class ExtensionTest(unittest.TestCase):
    def test_normalize_dot(self):
        self.assertEqual(normalize_extension(".PY"), "py")

    def test_parse_dedupes(self):
        self.assertEqual(parse_extensions("py, .sh,py"), ("py", "sh"))


if __name__ == "__main__":
    unittest.main()
