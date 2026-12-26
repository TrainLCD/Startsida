import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import sync_agents as sync


def block(text="共通の指示"):
    return sync.source_block(f"配布しない\n{sync.BEGIN}\n{text}\n{sync.END}\n固有の手順")


def item(name, **fields):
    return dict({"name": name, "owner": {"login": "TrainLCD"}, "default_branch": "dev",
                 "archived": False, "disabled": False, "visibility": "public"}, **fields)


class SyncTests(unittest.TestCase):
    def test_native_policy_requires_comparison_and_only_supplement_changes(self):
        for newline in ("\n", "\r\n"):
            for next_section in ("### 不具合修正", "## 乗車中の症状", ""):
                with self.subTest(newline=newline, next_section=next_section):
                    prefix = "# 固有規約\n\n" + sync.INVESTIGATION + "\n\n既存の詳細"
                    tail = "\n\n" + next_section + "\n" if next_section else ""
                    old = (prefix + tail).replace("\n", newline)
                    self.assertIsNone(sync.merge(old, block()))
                    first = sync.merge(old, block("補足"), supplement=True)
                    self.assertIsNone(sync.merge(first, block()))
                    self.assertEqual(sync.merge(first, block("補足"), supplement=True), first)
                    updated = sync.merge(first, block("改訂"), supplement=True)
                    expected = prefix + "\n\n" + block("改訂") + (tail or "\n")
                    self.assertEqual(updated, expected.replace("\n", newline))
                    with self.assertRaises(ValueError):
                        sync.merge(first.replace("補足", "直接編集"), block())
        with self.assertRaises(ValueError):
            sync.merge("別の規約", block(), supplement=True)
        with self.assertRaises(ValueError):
            sync.merge(old, block("## 重複"), supplement=True)

    def test_native_policy_never_publishes_the_full_block(self):
        with patch.object(sync, "read_agents", return_value=sync.INVESTIGATION), \
                patch.object(sync, "api") as api, contextlib.redirect_stdout(io.StringIO()):
            for mode in ("preview", "prepare", "publish"):
                self.assertEqual(sync.sync(item("Demo"), block(), mode), "pending")
            api.assert_not_called()

    def test_create_and_update_only_managed_section(self):
        first = sync.merge("", block())
        self.assertNotIn("配布しない", first)
        self.assertNotIn("固有の手順", first)
        self.assertEqual(sync.merge(first, block()), first)
        prefix = "ローカルルール\r\n"
        suffix = "\r\n## 残す項目\r\n"
        old = sync.merge(prefix, block()) + suffix
        updated = sync.merge(old, block("追加の規約"))
        self.assertEqual(updated, prefix + "\r\n" + block("追加の規約").replace(
            "\n", "\r\n") + "\r\n" + suffix)
        self.assertEqual(sync.merge(updated, block("追加の規約")), updated)

    def test_reject_invalid_or_modified_sections(self):
        for text in ["", sync.END + sync.BEGIN, block() + block()]:
            with self.assertRaises(ValueError):
                sync.source_block(text)
        with self.assertRaises(ValueError):
            block("[相対](docs/rules.md)")
        for text in [sync.BEGIN, sync.END, block() + block(), block().replace("共通", "編集"),
                     "あ" * 11000]:
            with self.assertRaises(ValueError):
                sync.merge(text, block())

    def test_org_selection(self):
        rows = [item("Startsida"), item("Archived", archived=True), item("Disabled", disabled=True),
                item("Outside", owner={"login": "Other"}), item("Active"),
                item("Private", visibility="private")]
        with patch.object(sync, "api", return_value=rows) as request:
            self.assertEqual(sync.targets([]), rows[-2:])
            request.assert_called_with("orgs/TrainLCD/repos?type=all&per_page=100", pages=True)
            self.assertEqual(sync.targets(["active", "Active"]), [rows[-2]])
            with self.assertRaises(ValueError):
                sync.targets(["Archived"])

    def test_no_writes_on_preview_no_diff_or_open_pr(self):
        with patch.object(sync, "publish") as publish, patch.object(sync, "prepare") as prepare, \
                patch.object(sync, "api") as api, contextlib.redirect_stdout(io.StringIO()):
            api.return_value = []
            sync.sync(item("Demo"), block(), "preview")
            self.assertEqual(api.call_count, 1)
            api.side_effect = [[{"name": "AGENTS.md", "type": "file", "sha": "a"}],
                               sync.merge("", block())]
            sync.sync(item("Demo"), block(), "publish")
            pr = {"head": {"ref": sync.PREFIX + sync.digest(block())[:12],
                           "repo": {"full_name": "TrainLCD/Demo"}},
                  "base": {"ref": "dev"}, "html_url": "pr"}
            api.side_effect = [[], [pr]]
            sync.sync(item("Demo"), block(), "publish")
            pr["head"]["ref"] = sync.PREFIX + "older"
            api.side_effect = [[], [pr]]
            with self.assertRaises(ValueError):
                sync.sync(item("Demo"), block(), "publish")
            publish.assert_not_called()
            prepare.assert_not_called()

    def test_review_and_issue_requirements(self):
        def validate(body):
            sync.validate_body(body, "TrainLCD/Demo", "dev", "abc", "Local-Agent-Review:",
                               False, "## 関連Issue")
        review = "Local-Agent-Review: PASS abc dev by Codex"
        body = f"## 関連Issue\nRefs TrainLCD/Example#12\n{review}"
        with patch.object(sync, "api") as api:
            for invalid in [body.replace("abc", "def"), body.replace(review, ""), body + "\n" + review,
                            body.replace("Refs TrainLCD/Example#12", "<!-- Refs #1 -->")]:
                with self.assertRaises(ValueError):
                    validate(invalid)
            api.assert_not_called()
            api.return_value = {"visibility": "private"}
            with self.assertRaises(ValueError):
                validate(body)
            api.side_effect = [{"visibility": "public"}, {"number": 12, "pull_request": {}}]
            with self.assertRaises(ValueError):
                validate(body)
            api.side_effect = [{"visibility": "public"}, {"number": 12}]
            validate(body)

    def test_preserve_required_checklist(self):
        original = "## テスト\n- [ ] make test"
        args = "TrainLCD/Demo", "dev", "abc", "チェックリストを省略・置換しない", False, original
        sync.validate_body(original.replace("[ ]", "[x]"), *args)
        with self.assertRaises(ValueError):
            sync.validate_body("## テスト\n文書のみ", *args)


class LocalGitTests(unittest.TestCase):
    """Exercise real Git against a local repository. Never connect to GitHub."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder = root / "review"
        self.work = self.folder / "repo"
        self.remote = root / "remote"
        self.remote.mkdir()
        self.url = str(self.remote)
        self.branch = sync.PREFIX + "test"
        self.old = "# Existing\n"
        self.new = sync.merge(self.old, block())
        sync.git(self.remote, "init", "-b", "dev")
        (self.remote / "AGENTS.md").write_text(self.old)
        (self.remote / "nested").mkdir()
        (self.remote / "nested/AGENTS.md").write_text("local")
        sync.git(self.remote, "add", "AGENTS.md", "nested")
        self.config = ["-c", "user.name=Test", "-c", "user.email=test@example.org"]
        sync.git(self.remote, *self.config, "commit", "-m", "base")
        with patch.object(sync, "github_identity", return_value=self.config):
            self.prepare()

    def prepare(self):
        sync.prepare(self.folder, self.url, "dev", self.branch, self.old, self.new)

    def verify(self):
        return sync.verify_commit(self.work, self.url, "dev", self.branch, self.new)

    def test_commit_waits_for_local_checks(self):
        rules = "コミット前に `make fmt && make clippy`\n" + sync.INVESTIGATION + "\n"
        (self.remote / "AGENTS.md").write_text(rules)
        sync.git(self.remote, *self.config, "commit", "-am", "local rules")
        folder = self.folder.parent / "staged"
        new = sync.merge(rules, block("補足"), supplement=True)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(sync.prepare(folder, self.url, "dev", self.branch, rules, new))
        work = folder / "repo"
        self.assertEqual(sync.git(work, "rev-parse", "HEAD"), sync.git(self.remote, "rev-parse", "dev"))
        self.assertEqual(sync.git(work, "diff", "--cached", "--name-only"), "AGENTS.md")
        with self.assertRaises(ValueError):
            sync.verify_commit(work, self.url, "dev", self.branch, new)
        sync.git(work, *self.config, "commit", "-m", "checked")
        self.assertTrue(sync.prepare(folder, self.url, "dev", self.branch, rules, new))
        sync.verify_commit(work, self.url, "dev", self.branch, new)

    def test_preserve_work_and_refuse_stale_base(self):
        self.verify()
        body = self.folder / "pr.md"
        body.write_text("edited")
        self.prepare()
        self.assertEqual(body.read_text(), "edited")
        self.assertEqual(sync.git(self.work, "show", "HEAD:nested/AGENTS.md"), "local")
        (self.work / "AGENTS.md").write_text("other")
        with self.assertRaises(ValueError):
            self.verify()
        (self.work / "AGENTS.md").write_text(self.new)
        sync.git(self.remote, *self.config, "commit", "--allow-empty", "-m", "changed base")
        with self.assertRaises(ValueError):
            self.verify()

    def test_publish_and_resume_after_failed_pr(self):
        sha = self.verify()
        body = (self.folder / "pr.md").read_text()
        args = self.folder, "TrainLCD/Demo", "dev", self.branch, sha, self.old, False
        real_run = sync.run
        calls = []

        def local_run(*cmd, **kwargs):
            if cmd[0] == "gh":
                self.assertEqual(cmd[1:3], ("pr", "create"))
                self.assertIn("TrainLCD/Demo", cmd)
                self.assertIn(self.branch, cmd)
                calls.append(cmd)
                if len(calls) == 1:
                    raise RuntimeError("PR creation interrupted")
                return "https://github.com/TrainLCD/Demo/pull/3"
            return real_run(*cmd, **kwargs)

        pr = {"head": {"sha": sha}, "base": {"ref": "dev"}, "body": body}
        with patch.object(sync, "run", side_effect=local_run), \
                patch.object(sync, "api", side_effect=[[], [], pr, [pr]]), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                sync.publish(*args)
            self.assertEqual(sync.git(self.remote, "rev-parse", self.branch), sha)
            self.assertNotEqual(sync.git(self.remote, "rev-parse", "dev"), sha)
            sync.publish(*args)
            with self.assertRaises(ValueError):
                sync.publish(*args)
            self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
