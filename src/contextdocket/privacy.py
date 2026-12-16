import os
import re
import stat
from fnmatch import fnmatchcase
from pathlib import Path

from .shield import risky


class Problem(Exception):
    """A message key, never underlying exception text."""


DENY = """.env .env.* .git .hg .svn node_modules .venv venv __pycache__ dist build coverage .coverage .contextdocket .pytest_cache .ruff_cache *.egg-info *.pem *.key *.p12 *.pfx *.log *.crt *.cer *.der *.jks *.keystore id_rsa* id_ed25519* id_ecdsa* id_dsa* .ssh .aws .npmrc .netrc credentials* secrets* *.exe *.dll *.bin *.zip *.png *.jpg *.db *.sqlite* *.pyc *.bak *.backup *.old *.db-* *.mdb *.sqlite3 *.p8 *.p7b *.ppk .gnupg .azure .config/gcloud .cache .mypy_cache .tox .nox .gradle .idea .yarn .pnpm-store site-packages .next out .venv-* .envrc *.env *.env.* .docker .kube .vault-token *.tar *.gz *.7z *.rar *.pdf *.jpeg *.gif *.mp4 *.mp3 *.woff* *.class""".split()


def unsafe(value: str) -> bool:
    return (
        not value.isprintable()
        or risky(value)
        or bool(
            re.search(
                r"(?i)(?:token|secret|password|api[_-]?key)[-_./ ]|[A-Za-z0-9_-]{32,}",
                value,
            )
        )
    )


def excluded(rel: str, extra: list[str]) -> bool:
    parts = rel.casefold().split("/")
    return (
        unsafe(rel)
        or "\\" in rel
        or ":" in rel
        or any(
            x in ("", ".", "..")
            or x.endswith((" ", "."))
            or any(fnmatchcase(x, p) for p in DENY)
            for x in parts
        )
        or any(
            fnmatchcase("/".join(parts[:i]), p.rstrip("/").casefold())
            or fnmatchcase(parts[i - 1], p.rstrip("/").casefold())
            for p in extra
            for i in range(1, len(parts) + 1)
        )
    )


def check(path: Path, directory: bool = False) -> None:
    s = path.lstat()
    if getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or not (
        stat.S_ISDIR(s.st_mode)
        if directory
        else stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    ):
        raise Problem("unsafe")


def root_path(path: Path) -> Path:
    if ".." in path.parts or str(path).startswith(("//", "\\\\")):
        raise Problem("unsafe")
    path = path.absolute()
    for p in (*reversed(path.parents), path):
        check(p, True)
    return path.resolve(strict=True)


def guard(root: Path, path: Path, directory: bool = False) -> None:
    check(root, True)
    for p in reversed(path.relative_to(root).parents):
        if p != Path("."):
            check(root / p, True)
    check(path, directory)
    if not path.resolve(strict=True).is_relative_to(root):
        raise Problem("unsafe")


def read(root: Path, path: Path, limit: int) -> bytes:
    guard(root, path)
    with os.fdopen(
        os.open(
            path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0),
        ),
        "rb",
    ) as f:
        opened = os.fstat(f.fileno())
        guard(root, path)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or not os.path.samestat(opened, path.lstat())
        ):
            raise Problem("unsafe")
        data = f.read(limit + 1)
    if len(data) > limit:
        raise Problem("oversize")
    return data
