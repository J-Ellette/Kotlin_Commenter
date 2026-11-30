import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app import CommenterApp


class AppTests(unittest.TestCase):
    def test_confirmation_controls_recursive_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "nested").mkdir()
            first = root / "a.kt"
            second = root / "nested" / "b.kt"
            first.write_text("a")
            second.write_text("b")
            app = SimpleNamespace(
                folder=Mock(get=Mock(return_value=temp)),
                style=Mock(get=Mock(return_value="Single-line")),
                text=Mock(get=Mock(return_value="hello")),
                show_errors=Mock(),
            )
            with patch("app.messagebox.askyesno", return_value=False), patch("app.messagebox.showinfo"):
                CommenterApp.apply_comments(app)
            self.assertEqual(first.read_text(), "a")
            with patch("app.messagebox.askyesno", return_value=True), patch("app.messagebox.showinfo") as info:
                CommenterApp.apply_comments(app)
            self.assertEqual(first.read_text(), "// hello\na")
            self.assertEqual(second.read_text(), "// hello\nb")
            info.assert_called_once()

    def test_partial_failures_are_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.kt").write_bytes(b"ok")
            (root / "b.kt").write_bytes(b"\xff")
            app = SimpleNamespace(
                folder=Mock(get=Mock(return_value=temp)),
                style=Mock(get=Mock(return_value="KDoc")),
                text=Mock(get=Mock(return_value="hello")),
                show_errors=Mock(),
            )
            with patch("app.messagebox.askyesno", return_value=True):
                CommenterApp.apply_comments(app)
            updated, errors = app.show_errors.call_args.args
            self.assertEqual(updated, 1)
            self.assertEqual(len(errors), 1)
            self.assertIn("b.kt", errors[0])
            self.assertIn("UTF-8", errors[0])


if __name__ == "__main__":
    unittest.main()
