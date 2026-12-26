#!/usr/bin/env python3
"""TrainLCD の各リポジトリで AGENTS.md の差分確認・準備・PR 提出を行います。"""

import argparse
import difflib
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
ORG = "TrainLCD"
BEGIN = "<!-- startsida:begin -->"
END = "<!-- startsida:end -->"
PREFIX = "feature/sync-startsida-agents-"
TITLE = "Startsida の共通調査方針を AGENTS.md に反映します"
LIMIT = 32768
INVESTIGATION = "## 設計・課題の起票・実装に先立つ調査"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def bounds(text):
    check(text.count(BEGIN) == text.count(END) == 1, "同期マーカーの欠落または重複")
    start, end = text.index(BEGIN), text.index(END)
    check(start < end and (not start or text[start - 1] == "\n")
          and text[start + len(BEGIN):].startswith(("\n", "\r\n"))
          and text[end - 1] == "\n"
          and text[end + len(END):].split("\n", 1)[0] in ("", "\r"),
          "同期マーカーの位置が不正です")
    return start, end + len(END)


def source_block(text):
    start, end = bounds(text)
    body = text[start + len(BEGIN):end - len(END)].strip()
    check(body and "<!-- startsida:" not in body, "共通部分が空か不正です")
    check(not re.search(r"\]\((?!https?://|#)", body), "共通部分に相対リンクがあります")
    return f"{BEGIN}\n<!-- startsida:sha256 {digest(body)} -->\n{body}\n{END}"


def managed_span(old):
    """Validate the existing block before considering any local policy."""
    if "<!-- startsida:" not in old:
        return None
    start, end = bounds(old)
    previous = old[start:end].replace("\r\n", "\n")
    parts = previous.split("\n", 2)
    check(len(parts) == 3, "共通部分が不正です")
    body = parts[2].removesuffix("\n" + END)
    check(parts[1] == f"<!-- startsida:sha256 {digest(body)} -->",
          "配布先で共通部分が変更されています。差分を確認してください")
    return start, end


def merge(old, block, *, supplement=False):
    """Only replace a complete, unmodified managed section."""
    newline = "\r\n" if "\r\n" in old else "\n"
    block = block.replace("\n", newline)
    span = managed_span(old)
    local = old if not span else old[:span[0]] + old[span[1]:]
    headings = list(re.finditer(r"^" + re.escape(INVESTIGATION) + r"[ \t]*\r?$", local, re.M))
    if headings and not supplement:
        # The heading identifies a potential overlap, not semantic equivalence.
        return None
    if supplement:
        check(len(headings) == 1, "補足先の調査規約を一意に特定できません")
        check(not re.search(r"^#{1,6} ", block, re.M), "補足に見出しは含めません")
    if span:
        start, end = span
        result = old[:start] + block + old[end:]
    elif supplement:
        following = re.compile(r"^#{1,6} ", re.M).search(old, headings[0].end())
        pos = following.start() if following else len(old)
        prefix = old[:pos].rstrip("\r\n")
        result = prefix + newline * 2 + block + (old[len(prefix):] or newline)
    else:
        separator = "" if not old else newline if old.endswith("\n") else newline * 2
        result = old + separator + block + newline
    check(len(result.encode()) <= LIMIT, f"AGENTS.md が {LIMIT} バイトを超えます")
    return result


def run(*args, cwd=ROOT):
    proc = subprocess.run(args, cwd=cwd, capture_output=True, timeout=180)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode(errors="replace").strip() or f"{args[0]} failed")
    return proc.stdout.decode()


def api(path, *, pages=False, raw=False):
    flags = ["--paginate", "--slurp"] if pages else []
    if raw:
        flags += ["-H", "Accept: application/vnd.github.raw+json"]
    data = run("gh", "api", "--hostname", "github.com", *flags, path)
    if raw:
        return data
    value = json.loads(data)
    return [item for page in value for item in page] if pages else value


def targets(requested):
    repos = api(f"orgs/{ORG}/repos?type=all&per_page=100", pages=True)
    available = {r["name"].lower(): r for r in repos
                 if r["owner"]["login"].lower() == ORG.lower()
                 and r["name"].lower() != "startsida" and not r["archived"]
                 and not r["disabled"]}
    names = {name.lower() for name in requested} or set(available)
    check(names and names <= available.keys(),
          f"対象外または取得できないリポジトリ: {sorted(names - available.keys())}")
    return [available[name] for name in sorted(names)]


def read_agents(repo, base):
    # A missing entry in a successful listing means a new file. A failed GET does not.
    entries = api(f"repos/{repo}/contents?ref={quote(base, safe='')}")
    check(isinstance(entries, list) and len(entries) < 1000, "ルート一覧を確認できません")
    for entry in entries:
        if entry["name"].lower() == "agents.md":
            check(entry["name"] == "AGENTS.md" and entry["type"] == "file",
                  "AGENTS.md の種類または大文字小文字を確認してください")
            return api(f"repos/{repo}/git/blobs/{entry['sha']}", raw=True)
    return ""


def git(path, *args):
    return run("git", *args, cwd=path).strip()


@cache
def github_identity():
    user = api("user")
    login = user["login"]
    return ["-c", f"user.name={login}", "-c",
            f"user.email={user['id']}+{login}@users.noreply.github.com"]


def template(work):
    for path in git(work, "ls-files").splitlines():
        if path.lower() in ("pull_request_template.md", ".github/pull_request_template.md",
                            "docs/pull_request_template.md"):
            return git(work, "show", f"HEAD:{path}")
    return ""


def prepare(folder, url, base, branch, old, new):
    """Return True when the local commit is ready for verification."""
    work = folder / "repo"
    if folder.exists():
        check(work.is_dir() and (folder / "pr.md").is_file(),
              f"準備中の作業があります: {folder}")
        return True
    folder.mkdir(parents=True, mode=0o700)
    run("git", "clone", "--filter=blob:none", "--no-checkout", "--single-branch",
        "--branch", base, url, str(work))
    git(work, "sparse-checkout", "set", "--no-cone", "/AGENTS.md", "/README.md",
        "/CONTRIBUTING.md", "/.github/", "/docs/pull_request_template.md",
        "/pull_request_template.md", "/PULL_REQUEST_TEMPLATE.md")
    git(work, "fetch", "origin", f"+refs/heads/{base}:refs/remotes/origin/{base}")
    git(work, "switch", "-c", branch, f"origin/{base}")
    target = work / "AGENTS.md"
    check(not target.is_symlink() and (target.read_bytes() if target.exists() else b"") == old.encode(),
          "取得時に AGENTS.md が変化したか通常ファイルではありません")
    tracked = target.exists()
    target.write_bytes(new.encode())
    check(git(work, "status", "--porcelain", "--untracked-files=all") in
          ("M AGENTS.md", "?? AGENTS.md"), "想定外の変更があります")
    git(work, "add", *(["-u"] if tracked else []), "--", "AGENTS.md")
    git(work, "diff", "--cached", "--check")
    body = template(work) or (
        "## 概要\n\n## 変更内容\n\n"
        "ルートの `AGENTS.md` に TrainLCD 共通の調査方針を反映します。"
        "リポジトリ固有の指示や配下のファイルは変更しません。\n\n"
        "## 検証\n\n`git diff --check` と同期対象の差分・サイズを確認しました。"
    )
    body = body.replace("## 概要\n", f"## 概要\n\n{TITLE}。\n", 1)
    body = body.replace("- [ ] ドキュメント", "- [x] ドキュメント")
    (folder / "pr.md").write_text(body.rstrip() + "\n", encoding="utf-8")
    if "make fmt && make clippy" in old and "コミット前" in old:
        # Do not execute repository code automatically.
        print(f"{work}: コミット前の検証が必要です。ステージ済みの差分を確認してください。")
        print(run("git", "diff", "--cached", cwd=work))
        return False
    identity = subprocess.run(["git", "var", "GIT_AUTHOR_IDENT"], cwd=work, capture_output=True)
    flags = github_identity() if identity.returncode else []
    git(work, *flags, "commit", "-m", TITLE)
    return True


def verify_commit(work, url, base, branch, new):
    check(git(work, "remote", "get-url", "origin") == url
          and git(work, "remote", "get-url", "--push", "--all", "origin") == url,
          "origin が対象と一致しません")
    check(git(work, "branch", "--show-current") == branch
          and not git(work, "status", "--porcelain", "--untracked-files=all"),
          "作業ブランチまたは未コミットの変更を確認してください")
    git(work, "fetch", "origin", f"+refs/heads/{base}:refs/remotes/origin/{base}")
    parent = git(work, "rev-parse", f"origin/{base}")
    sha = git(work, "rev-parse", "HEAD")
    check(git(work, "show", "-s", "--format=%P", sha) == parent,
          "ベースまたはコミットが変更されています。最新のベースで再準備してください")
    check(git(work, "diff", "--name-only", parent, sha) == "AGENTS.md"
          and git(work, "ls-tree", sha, "AGENTS.md").startswith("100644 blob ")
          and run("git", "show", f"{sha}:AGENTS.md", cwd=work) == new,
          "差分が予定した AGENTS.md と一致しません")
    git(work, "diff", "--check", parent, sha)
    return sha


def validate_body(body, repo, base, sha, old, private, original):
    visible = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    check(visible.strip(), "pr.md を仕上げてください")
    if original:
        headings = r"^##+ .+$"
        check(re.findall(headings, original, re.M) == re.findall(headings, visible, re.M),
              "PR テンプレートの見出しを維持してください")
        if "チェックリストを省略" in old:
            items = r"^- \[[ xX]\] (.+)$"
            check(re.findall(items, original, re.M) == re.findall(items, visible, re.M),
                  "PR テンプレートのチェックリストを維持してください")
    if "Local-Agent-Review:" in old:
        records = re.findall(r"^Local-Agent-Review:.*$", visible, re.M)
        check(len(records) == 1 and re.fullmatch(
            rf"Local-Agent-Review: PASS {sha} {re.escape(base)} by [^<\s].*", records[0]),
            "最終 SHA に対するローカルレビューの記録が 1 件必要です")
    section = re.search(r"^## 関連Issue[^\n]*\n(.*?)(?=^## |\Z)", visible, re.M | re.S)
    if section or "関連Issue" in old or "Required Issue Linkage" in old or "関連Issue" in original:
        links = re.findall(r"(?:Refs|Closes) (?:(TrainLCD/[\w.-]+))?#([1-9]\d*)\b",
                           section[1] if section else "")
        check(links, "関連Issue 節に実在する Issue を記載してください")
        for owner_repo, number in links:
            linked = owner_repo or repo
            if linked != repo and not private:
                check(api(f"repos/{linked}")["visibility"] == "public",
                      "公開 PR に非公開の参照は記載できません")
            issue = api(f"repos/{linked}/issues/{number}")
            check("pull_request" not in issue and issue["number"] == int(number),
                  "関連先が Issue ではありません")


def publish(folder, repo, base, branch, sha, old, private):
    work = folder / "repo"
    body_path = folder / "pr.md"
    body = body_path.read_text(encoding="utf-8")
    validate_body(body, repo, base, sha, old, private, template(work))
    ref = f"refs/heads/{branch}"
    remote = git(work, "ls-remote", "--heads", "origin", ref)
    history = api(f"repos/{repo}/pulls?state=all&head={ORG}:{branch}")
    check(not history, "同じブランチの PR 履歴を確認してください")
    if remote:
        check(remote.split()[0] == sha, "同名のリモートブランチが別の SHA を指しています")
    else:
        git(work, "push", "origin", f"{sha}:{ref}")
    assigned = bool(re.search(r"(?:@TinyKitten|assign.{0,60}TinyKitten)", old, re.I))
    flags = ["--assignee", "TinyKitten"] if assigned else []
    url = run("gh", "pr", "create", "--repo", repo, "--base", base, "--head", branch,
              "--title", TITLE, "--body-file", str(body_path), *flags, cwd=work).strip()
    print(f"{repo}: {url}", flush=True)
    pr = api(f"repos/{repo}/pulls/{int(url.rstrip('/').split('/')[-1])}")
    check(pr["head"]["sha"] == sha and pr["base"]["ref"] == base
          and (pr["body"] or "").strip().splitlines() == body.strip().splitlines()
          and (not assigned or "TinyKitten" in [a["login"] for a in pr["assignees"]]),
          f"作成した PR の本文・担当者・ブランチを確認してください: {url}")


def sync(item, block, mode, supplement=None):
    name, base = item["name"], item["default_branch"]
    repo = f"{ORG}/{name}"
    check(base, "既定ブランチがありません")
    old = read_agents(repo, base)
    new = merge(old, supplement or block, supplement=supplement is not None)
    if new is None:
        print(f"{repo} ({base}): 既存の調査規約と要照合。自動追記を保留します。")
        return "pending"
    if new == old:
        print(f"{repo}: 変更なし")
        return
    key = digest(block + (supplement or ""))[:12]
    branch = PREFIX + key
    print(f"{repo} ({base}): {len(old.encode())} → {len(new.encode())} bytes")
    if mode == "preview":
        print("".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                           "a/AGENTS.md", "b/AGENTS.md")))
        return
    if mode == "publish":
        check(item.get("permissions", {}).get("push", True), "push 権限がありません")
    pulls = api(f"repos/{repo}/pulls?state=open&per_page=100", pages=True)
    for pr in pulls:
        if pr["head"]["ref"].startswith(PREFIX) and pr["head"]["repo"] and (
                pr["head"]["repo"]["full_name"] == repo):
            check(pr["head"]["ref"] == branch and pr["base"]["ref"] == base,
                  f"別の同期 PR が未完了です: {pr['html_url']}")
            print(f"{repo}: 同期 PR がオープンです {pr['html_url']}")
            return
    url = f"https://github.com/{repo}.git"
    folder = ROOT / ".local" / "agent-sync" / key / name
    if mode == "prepare" and not prepare(folder, url, base, branch, old, new):
        return "pending"
    work = folder / "repo"
    check((folder / "pr.md").is_file(), f"先に --prepare を実行してください: {folder}")
    sha = verify_commit(work, url, base, branch, new)
    if mode == "prepare":
        print(f"{repo}: {sha} {folder}")
        print(run("git", "diff", f"origin/{base}...{sha}", cwd=work))
    else:
        publish(folder, repo, base, branch, sha, old, item["visibility"] != "public")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", default=[], metavar="NAME",
                        help="TrainLCD 配下の名前。複数指定可。省略時は全対象")
    parser.add_argument("--supplement", type=Path, metavar="FILE",
                        help="既存の調査規約に補う本文。--repo で 1 件指定")
    mode = parser.add_mutually_exclusive_group()
    for arg, operation, help_text in [
        ("--dry-run", "preview", "差分のみ表示（既定）"),
        ("--prepare", "prepare", "ローカルにレビュー用コミットと PR 本文を準備"),
        ("--publish", "publish", "準備したコミットを push し PR を提出"),
    ]:
        mode.add_argument(arg, action="store_const", const=operation, dest="mode", help=help_text)
    parser.set_defaults(mode="preview")
    args = parser.parse_args()
    if args.supplement and len(args.repo) != 1:
        parser.error("--supplement は --repo を 1 件指定してください")
    os.environ["GH_HOST"] = "github.com"
    os.environ["GH_PROMPT_DISABLED"] = "1"
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    errors = (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired, KeyError)
    try:
        block = source_block((ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        supplement = None
        if args.supplement:
            text = args.supplement.read_text(encoding="utf-8")
            supplement = source_block(f"{BEGIN}\n{text}\n{END}")
        selected = targets(args.repo)
    except errors as error:
        print(error, file=sys.stderr)
        return 1
    failed = pending = 0
    for item in selected:
        try:
            if sync(item, block, args.mode, supplement) == "pending":
                pending += 1
        except errors as error:
            failed += 1
            print(f"{item['name']}: {error}", file=sys.stderr)
    print(f"対象 {len(selected)} 件、保留 {pending} 件、失敗 {failed} 件")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
