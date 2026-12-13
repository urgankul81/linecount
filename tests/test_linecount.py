import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from linecount import (
    count_text,
    format_table,
    main,
    normalize_extension,
    parse_extensions,
    scan_paths,
)


class CountTextTest(unittest.TestCase):
    def test_counts_code_comment_and_blank(self):
        stats = count_text("# header\n\nprint('x')  # inline\n")
        self.assertEqual((stats.code, stats.comment, stats.blank), (1, 1, 1))

    def test_whitespace_only_line_is_blank(self):
        stats = count_text("   \n\t\n")
        self.assertEqual(stats.blank, 2)

    def test_indented_comment(self):
        stats = count_text("    # note\nvalue = 1\n")
        self.assertEqual((stats.code, stats.comment), (1, 1))

    def test_empty_text(self):
        stats = count_text("")
        self.assertEqual(stats.as_dict(), {"code": 0, "comment": 0, "blank": 0})

    def test_custom_prefix(self):
        stats = count_text("// note\nvalue = 1\n", ("//",))
        self.assertEqual((stats.code, stats.comment), (1, 1))


class ExtensionTest(unittest.TestCase):
    def test_normalize_dot(self):
        self.assertEqual(normalize_extension(".PY"), "py")

    def test_normalize_rejects_slash(self):
        with self.assertRaises(ValueError):
            normalize_extension("a/b")

    def test_parse_dedupes(self):
        self.assertEqual(parse_extensions("py, .sh,py"), ("py", "sh"))

    def test_parse_requires_value(self):
        with self.assertRaises(ValueError):
            parse_extensions(" , ")


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_scan_filters_extensions_and_counts(self):
        self.write("a.py", "# note\nprint('x')\n\n")
        self.write("b.sh", "#!/bin/sh\necho hi\n")
        self.write("c.txt", "ignored\n")
        summary = scan_paths([self.root], ["py", "sh"])
        self.assertEqual(summary["files"], 2)
        self.assertEqual(summary["total"], {"code": 2, "comment": 2, "blank": 1})
        self.assertEqual(summary["by_extension"]["py"]["files"], 1)
        self.assertEqual(summary["by_extension"]["sh"]["comment"], 1)

    def test_hidden_excluded_by_default(self):
        self.write("visible.py", "x = 1\n")
        self.write(".hidden.py", "x = 1\n")
        self.write(".cache/deep.py", "x = 1\n")
        summary = scan_paths([self.root], ["py"])
        self.assertEqual(summary["files"], 1)
        hidden = scan_paths([self.root], ["py"], include_hidden=True)
        self.assertEqual(hidden["files"], 3)

    def test_missing_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            scan_paths([self.root / "missing"], ["py"])

    def test_single_file_root(self):
        path = self.write("one.py", "x = 1\n")
        summary = scan_paths([path], ["py"])
        self.assertEqual(summary["files"], 1)


class FormatTest(unittest.TestCase):
    def test_table_contains_total(self):
        summary = {
            "files": 1,
            "total": {"code": 2, "comment": 1, "blank": 0},
            "by_extension": {
                "py": {"files": 1, "code": 2, "comment": 1, "blank": 0},
            },
        }
        table = format_table(summary)
        self.assertIn("total", table)
        self.assertIn("py", table)
        self.assertIn("2", table)

    def test_json_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text("# c\nx = 1\n", encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([tmp, "--ext", "py", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["files"], 1)
        self.assertEqual(payload["total"]["code"], 1)
        self.assertEqual(payload["total"]["comment"], 1)

    def test_invalid_extension_exits(self):
        with self.assertRaises(SystemExit) as ctx:
            main([".", "--ext", " , "])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
