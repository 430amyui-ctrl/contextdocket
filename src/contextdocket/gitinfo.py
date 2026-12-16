import os
import re
import stat
import subprocess
import threading
import time
from pathlib import Path

from .privacy import Problem, excluded, guard, read, unsafe


def executable() -> str | None:
    # Do not search the scanned directory or relative PATH entries.
    for folder in os.get_exec_path():
        if not os.path.isabs(folder):
            continue
        candidate = Path(folder) / ("git.exe" if os.name == "nt" else "git")
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate.resolve())
    return None


def check_worktree(root: Path) -> None:
    # Git independently walks the worktree. Refuse redirected/nested trees.
    pending = [root]
    count = 0
    end = time.monotonic() + 3
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as items:
            for item in items:
                count += 1
                if count > 60000 or time.monotonic() > end:
                    raise Problem("git_limit")
                if item.name.casefold() == ".git":
                    if folder != root:
                        raise Problem("git_layout")
                    continue
                info = os.lstat(item.path)
                if getattr(
                    info, "st_file_attributes", 0
                ) & stat.FILE_ATTRIBUTE_REPARSE_POINT or stat.S_ISLNK(info.st_mode):
                    raise Problem("git_layout")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(Path(item.path))
                elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise Problem("git_layout")


def preflight(root: Path) -> None:
    meta = root / ".git"
    guard(root, meta, True)
    config = read(root, meta / "config", 65536).decode("utf8")
    section = ""
    for line in config.splitlines():
        line = line.strip().lower()
        if not line or line.startswith(("#", ";")):
            continue
        if line.endswith("\\"):
            raise Problem("git_config")
        if line.startswith("["):
            if not re.fullmatch(
                r'\[(core|user|remote "[^"\\]+"|branch "[^"\\]+"|push|pull|fetch|commit|init|gui)\]',
                line,
            ):
                raise Problem("git_config")
            section = line
        elif "=" not in line or (
            section == "[core]"
            and line.split("=")[0].strip()
            not in {
                "repositoryformatversion",
                "filemode",
                "bare",
                "logallrefupdates",
                "ignorecase",
                "symlinks",
                "autocrlf",
                "precomposeunicode",
                "eol",
                "longpaths",
            }
        ):
            raise Problem("git_config")
    for path in (
        "objects/info/alternates",
        "objects/info/http-alternates",
        "commondir",
        "config.worktree",
        "info/grafts",
        "modules",
        "shallow.lock",
    ):
        if os.path.lexists(meta / path):
            raise Problem("git_layout")
    # Reject redirected metadata, including internal links.
    pending = [meta]
    count = 0
    end = time.monotonic() + 3
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as items:
            for item in items:
                count += 1
                if count > 50000 or time.monotonic() > end:
                    raise Problem("git_limit")
                directory = item.is_dir(follow_symlinks=False)
                guard(root, Path(item.path), directory)
                if directory:
                    pending.append(Path(item.path))


def run(root: Path, git: str, *args: str) -> bytes:
    env = {
        k: os.environ[k]
        for k in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP")
        if k in os.environ
    }
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_ATTR_NOSYSTEM="1",
        LC_ALL="C",
    )
    argv = [
        git,
        "--no-pager",
        f"--git-dir={root / '.git'}",
        f"--work-tree={root}",
        "-c",
        "core.fsmonitor=false",
        "-c",
        f"core.hooksPath={os.devnull}",
        "-c",
        f"core.excludesFile={os.devnull}",
        "-c",
        "core.untrackedCache=false",
        *args,
    ]
    with subprocess.Popen(
        argv,
        cwd=Path(git).parent,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:
        timer = threading.Timer(5, proc.kill)
        timer.start()
        try:
            output = proc.stdout.read(4194305)
            if len(output) > 4194304:
                proc.kill()
                raise Problem("git_limit")
            if proc.wait() != 0:
                raise Problem("git_error")
            return output
        finally:
            timer.cancel()


def inspect(root: Path, extra: list[str]) -> tuple[dict, set[str]]:
    if not os.path.lexists(root / ".git"):
        return {"state": "not_repository"}, set()
    git = executable()
    if not git:
        return {"state": "unavailable"}, set()
    try:
        if Path(git).is_relative_to(root):
            raise Problem("git_layout")
        preflight(root)
        check_worktree(root)
        raw = run(
            root,
            git,
            "status",
            "--porcelain=v1",
            "-z",
            "--branch",
            "--untracked-files=all",
            "--ignored=matching",
            "--ignore-submodules=all",
        )
        rows = iter(raw.decode("utf8").rstrip("\0").split("\0"))
        head = next(rows)
        if not head.startswith("## "):
            raise Problem("git_error")
        unborn = head.startswith(("## No commits yet on ", "## Initial commit on "))
        branch = head[3:].split("...")[0]
        if unborn:
            branch = branch.split(" on ", 1)[1]
        commit = (
            None
            if unborn
            else run(root, git, "rev-parse", "--verify", "HEAD").decode().strip()
        )
        if commit and not re.fullmatch("[a-f0-9]{40,64}", commit):
            raise Problem("git_error")
        if branch.startswith("HEAD ("):
            branch = None
        elif unsafe(branch):
            branch = "[redacted]"
        changes = []
        ignored = set()
        omitted = 0
        for row in rows:
            code, path = row[:2], row[3:].rstrip("/")
            old = next(rows) if "R" in code or "C" in code else None
            if code == "!!":
                ignored.add(path)
            elif excluded(path, extra) or (old and excluded(old, extra)):
                omitted += 1
            else:
                changes.append({"xy": code, "path": path, "from": old})
        return {
            "state": "unborn" if unborn else "detached" if branch is None else "ok",
            "branch": branch,
            "commit": commit,
            "changes": sorted(changes, key=lambda x: x["path"]),
            "omitted": omitted,
        }, ignored
    except (OSError, ValueError, StopIteration, Problem, subprocess.SubprocessError):
        return {"state": "restricted"}, set()
