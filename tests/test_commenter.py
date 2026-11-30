import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from commenter import add_comment, find_kotlin_files, format_comment


class CommenterTests(unittest.TestCase):
    def test_formats_multiline_text_in_each_style(self):
        self.assertEqual(format_comment("hello\nworld", "Single-line"), b"// hello\n// world\n")
        self.assertEqual(format_comment("hello\nworld", "Multi-line"), b"/*\n * hello\n * world\n */\n")
        self.assertEqual(format_comment("hello\nworld", "KDoc"), b"/**\n * hello\n * world\n */\n")

    def test_rejects_empty_text_and_block_delimiters(self):
        for text, style in [(" \n ", "Single-line"), ("a */ b", "KDoc"), ("a /* b", "Multi-line")]:
            with self.subTest(text=text, style=style), self.assertRaises(ValueError):
                format_comment(text, style)
        self.assertEqual(format_comment("/* */", "Single-line"), b"// /* */\n")

    def test_finds_nested_files_without_following_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "nested").mkdir()
            (root / "a.kt").write_text("")
            (root / "nested" / "b.kt").write_text("")
            (root / "nested" / "c.kts").write_text("")
            if hasattr(os, "symlink"):
                try:
                    (root / "link.kt").symlink_to(root / "a.kt")
                    (root / "linked-dir").symlink_to(root / "nested", target_is_directory=True)
                except OSError:
                    pass
            self.assertEqual(find_kotlin_files(root), [root / "a.kt", root / "nested" / "b.kt"])

    def test_preserves_bom_shebang_crlf_content_and_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "script.kt"
            path.write_bytes(b"\xef\xbb\xbf#!/usr/bin/env kotlin\r\nfun main() {}\r\n")
            path.chmod(0o751)
            add_comment(path, "Hello\nworld", "KDoc")
            self.assertEqual(
                path.read_bytes(),
                b"\xef\xbb\xbf#!/usr/bin/env kotlin\r\n/**\r\n * Hello\r\n * world\r\n */\r\nfun main() {}\r\n",
            )
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o751)

    def test_shebang_without_newline_and_empty_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "a.kt"
            path.write_bytes(b"#!/bin/kotlin")
            add_comment(path, "note", "Single-line")
            self.assertEqual(path.read_bytes(), b"#!/bin/kotlin\n// note\n")
            path.write_bytes(b"")
            add_comment(path, "note", "Multi-line")
            self.assertEqual(path.read_bytes(), b"/*\n * note\n */\n")

    def test_failed_replace_leaves_original_and_cleans_temporary_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "a.kt"
            path.write_bytes(b"fun main() {}")
            with patch("commenter.os.replace", side_effect=OSError("cannot replace")):
                with self.assertRaisesRegex(OSError, "cannot replace"):
                    add_comment(path, "note", "Single-line")
            self.assertEqual(path.read_bytes(), b"fun main() {}")
            self.assertEqual(list(Path(temp).iterdir()), [path])

    def test_non_utf8_and_nul_files_are_not_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "a.kt"
            for content in [b"\xff\xfeh\x00", b"f\x00u\x00n\x00"]:
                with self.subTest(content=content):
                    path.write_bytes(content)
                    with self.assertRaises(ValueError):
                        add_comment(path, "note", "Single-line")
                    self.assertEqual(path.read_bytes(), content)

    def test_rejects_file_changed_during_write(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "a.kt"
            path.write_bytes(b"old")
            real_chmod = os.chmod

            def change_original(temp_path, mode):
                real_chmod(temp_path, mode)
                path.write_bytes(b"new content")

            with patch("commenter.os.chmod", side_effect=change_original):
                with self.assertRaisesRegex(OSError, "changed while"):
                    add_comment(path, "note", "Single-line")
            self.assertEqual(path.read_bytes(), b"new content")
            self.assertEqual(list(Path(temp).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
