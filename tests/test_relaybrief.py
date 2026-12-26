from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from relaybrief.cli import RelayError, create_brief, main, render_markdown, parse_status


class GitRepoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "demo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "RelayBrief test")
        self.git("config", "user.email", "test@example.invalid")
        self.write("README.md", "# Sample\nA local example.\n")
        self.write("app.py", "print('hello')\n")
        self.write(".gitignore", "ignored.txt\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_metadata_only_and_no_remote(self):
        self.git("remote", "add", "origin", "https://u:private-token@example.invalid/demo")
        brief = create_brief(self.root)
        self.assertEqual(brief.branch, "main")
        self.assertEqual(brief.total_files, 3)
        self.assertEqual(brief.excerpts, [])
        rendered = render_markdown(brief)
        self.assertNotIn("A local example.", rendered)
        self.assertNotIn("private-token", rendered)
        self.assertNotIn(str(self.root.parent), rendered)

    def test_changes_and_nested_directory(self):
        self.write("app.py", "print('changed')\n")
        (self.root / "nested").mkdir()
        brief = create_brief(self.root / "nested")
        self.assertEqual(brief.repository, "demo")
        self.assertEqual(brief.changes[0].path, "app.py")
        self.assertEqual(brief.changes[0].status, " M")

    def test_be_explicit_about_untracked_and_ignored(self):
        self.write("new file.txt", "new")
        self.write("ignored.txt", "ignored")
        self.assertNotIn("new file.txt", create_brief(self.root).files)
        brief = create_brief(self.root, untracked=True, include=["new file.txt"])
        self.assertIn("new file.txt", brief.files)
        self.assertNotIn("ignored.txt", brief.files)
        self.assertEqual(brief.excerpts[0].text, "new")
        with self.assertRaises(RelayError):
            create_brief(self.root, untracked=True, include=["ignored.txt"])

    def test_secret_paths_removed_even_when_tracked(self):
        self.write(".env.local", "TOP=hidden")
        self.write("config/secrets.json", "{}")
        self.write("cert.pem", "private")
        self.git("add", ".")
        brief = create_brief(self.root)
        for name in (".env.local", "config/secrets.json", "cert.pem"):
            self.assertNotIn(name, render_markdown(brief))
            with self.assertRaises(RelayError):
                create_brief(self.root, include=[name])
        self.assertEqual(brief.excluded_sensitive_entries, 6)

    def test_explicit_excerpt_and_truncation(self):
        self.write("README.md", "```\n" + "word\n" * 100)
        brief = create_brief(self.root, include=["README.md"], max_bytes=128)
        self.assertTrue(brief.excerpts[0].truncated)
        self.assertLessEqual(len(brief.excerpts[0].text.encode()), 128)
        self.assertIn("````text", render_markdown(brief))

    def test_content_secret_block(self):
        for text in ("api_key = 'example-fake-key-123'", "-----BEGIN PRIVATE KEY-----", "url = 'https://username:password@example.invalid'", "token = 'ghp_123456789012345678901234567890'"):
            with self.subTest(text=text):
                self.write("app.py", text)
                with self.assertRaises(RelayError):
                    create_brief(self.root, include=["app.py"])

    def test_note_secret_block(self):
        brief = create_brief(self.root, goal="api_key=example-fake-key-123", notes=["password=not-a-real-secret"])
        self.assertIn("omitted", brief.goal)
        self.assertNotIn("not-a-real-secret", render_markdown(brief))

    def test_binary_and_symlink_block(self):
        (self.root / "blob").write_bytes(b"\x00\x01\x02")
        self.git("add", "blob")
        with self.assertRaises(RelayError):
            create_brief(self.root, include=["blob"])
        target = Path(self.tmp.name) / "outside.txt"
        target.write_text("do not include", encoding="utf-8")
        try:
            (self.root / "shortcut").symlink_to(target)
        except (OSError, NotImplementedError):
            return
        self.git("add", "shortcut")
        with self.assertRaises(RelayError):
            create_brief(self.root, include=["shortcut"])

    def test_traversal_and_untracked_block(self):
        self.write("private.txt", "private")
        for path in ("../secret", "/etc/passwd", "./README.md", "private.txt"):
            with self.assertRaises(RelayError):
                create_brief(self.root, include=[path])

    def test_rename_and_unicode(self):
        self.git("mv", "app.py", "new café.py")
        brief = create_brief(self.root)
        self.assertEqual(brief.changes[0].original_path, "app.py")
        self.assertEqual(brief.changes[0].path, "new café.py")
        self.assertIn("new café.py", render_markdown(brief))

    def test_inventory_truncation(self):
        self.write("extra.md", "hi")
        self.git("add", "extra.md")
        brief = create_brief(self.root, max_files=2)
        self.assertEqual(len(brief.files), 2)
        self.assertEqual(brief.total_files, 4)

    def test_json_and_existing_file_protection(self):
        out = self.root / "handoff.json"
        with redirect_stderr(StringIO()) as stderr:
            self.assertEqual(main([str(self.root), "--format", "json", "--out", str(out)]), 0)
            first = out.read_text(encoding="utf-8")
            self.assertEqual(json.loads(first)["schema_version"], 1)
            self.assertEqual(main([str(self.root), "--out", str(out)]), 2)
            self.assertIn("already exists", stderr.getvalue())
            self.assertEqual(out.read_text(encoding="utf-8"), first)

    def test_stdout_and_goal(self):
        with redirect_stdout(StringIO()) as stdout:
            self.assertEqual(main([str(self.root), "--goal", "Fix tests", "--note", "Confirm expected output"]), 0)
        self.assertIn("Fix tests", stdout.getvalue())
        self.assertIn("Confirm expected output", stdout.getvalue())

    def test_unborn_branch(self):
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        subprocess.run(["git", "-C", str(empty), "init", "-q", "-b", "main"], check=True)
        brief = create_brief(empty)
        self.assertIsNone(brief.head)
        self.assertEqual(brief.files, [])

    def test_nonrepo_message(self):
        with self.assertRaisesRegex(RelayError, "Git working tree"):
            create_brief(Path(self.tmp.name))

    def test_status_parser_preserves_newline_filename(self):
        actual = parse_status(b"?? odd\nname.txt\x00")
        self.assertEqual(actual[0].path, "odd\nname.txt")


if __name__ == "__main__":
    unittest.main()
