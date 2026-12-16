"""Check distribution contents, checksums and independent installation."""

import argparse
import hashlib
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {
    ".venv",
    ".contextdocket",
    "__pycache__",
    ".git",
    "start_codex.txt",
    "contextdocket_phase04_master.md",
    "dev_log.md",
    ".pytest_cache",
    ".ruff_cache",
}
PRIVATE_EXT = {".db", ".bak", ".key", ".pem", ".log", ".sqlite", ".zip"}


def check_files(names: list[str]) -> None:
    for name in names:
        path = PurePosixPath(name)
        parts = {p.casefold() for p in path.parts}
        if (
            path.is_absolute()
            or ".." in parts
            or parts & FORBIDDEN
            or path.suffix in PRIVATE_EXT
            or any(p.startswith(".env") for p in parts)
        ):
            raise ValueError("Unexpected private or unsafe archive entry")
    assert any(PurePosixPath(n).name == "LICENSE" for n in names)
    assert any(n.endswith("/schemas/project-state.schema.json") for n in names)


def verify_archives(directory: Path) -> list[Path]:
    expected = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    version = expected["version"]
    wheel = directory / f"contextdocket-{version}-py3-none-any.whl"
    source = directory / f"contextdocket-{version}.tar.gz"
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        check_files(names)
        assert all(
            n.startswith(("contextdocket/", f"contextdocket-{version}.dist-info/"))
            for n in names
        )
        wheel_meta = archive.read(
            next(n for n in names if n.endswith(".dist-info/METADATA"))
        )
    with tarfile.open(source) as archive:
        check_files(archive.getnames())
        assert all(m.isdir() or m.isfile() for m in archive.getmembers())
        stream = archive.extractfile(f"contextdocket-{version}/PKG-INFO")
        assert stream is not None
        source_meta = stream.read()
    for raw in (wheel_meta, source_meta):
        data = BytesParser(policy=policy.default).parsebytes(raw)
        assert data["Name"] == expected["name"] and data["Version"] == version
        assert data["Requires-Python"] == expected["requires-python"]
    (directory / "SHA256SUMS.txt").write_text(
        "".join(
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
            for p in (wheel, source)
        ),
        encoding="ascii",
    )
    print(f"Archive content and metadata verified for {version}")
    return [wheel, source]


def verify_install(archive: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="contextdocket-artifact-") as temp:
        env = Path(temp) / "venv"
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
        python = env / (
            "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
        )
        install = f"contextdocket[dev] @ {archive.resolve().as_uri()}"
        for args in (
            ["-m", "pip", "install", install],
            ["-I", "-m", "pip", "check"],
            [
                "-I",
                "-c",
                "from pathlib import Path; import sys, contextdocket as c; print(c.__file__); assert Path(c.__file__).is_relative_to(sys.prefix)",
            ],
            ["-I", "-m", "contextdocket", "--version"],
            ["-I", "-m", "pytest", "-q", "-o", "pythonpath="],
        ):
            subprocess.run([str(python), *args], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    for artifact in verify_archives(args.dist):
        if args.test:
            verify_install(artifact)
