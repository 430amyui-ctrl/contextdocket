"""List the installed runtime closure and distribution license declarations."""

import argparse
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def inventory() -> list[tuple[str, str, str]]:
    pending = ["typer", "rich", "pydantic", "jsonschema"]
    visited = {}
    while pending:
        package = canonicalize_name(pending.pop())
        if package in visited:
            continue
        dist = distribution(package)
        license_name = dist.metadata.get("License-Expression")
        if not license_name:
            classes = [
                name.rpartition(" :: ")[2]
                for name in dist.metadata.get_all("Classifier", [])
                if name.startswith("License ::")
            ]
            license_name = ", ".join(classes) or "Review upstream license"
        visited[package] = (package, dist.version, license_name)
        for entry in dist.requires or []:
            req = Requirement(entry)
            if not req.marker or req.marker.evaluate({"extra": ""}):
                pending.append(req.name)
    return sorted(visited.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pins", type=Path)
    args = parser.parse_args()
    rows = inventory()
    for package, version, license_name in rows:
        print(f"| {package} | {version} | {license_name} |")
    if args.pins:
        args.pins.write_text(
            "".join(f"{k}=={v}\n" for k, v, _ in rows), encoding="utf-8"
        )
