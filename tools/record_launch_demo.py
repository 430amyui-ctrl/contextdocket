"""Capture actual CONTEXTDOCKET 0.1.0 JSON CLI results and render launch media."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK = "#ecf3fb"
MUTED = "#aebdce"
BLUE = "#a9c9ff"
GREEN = "#a3dfbf"
AMBER = "#ffd093"


def font(name: str, size: int, fallback: str):
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
    return ImageFont.truetype(str(path) if path.is_file() else fallback, size)


def capture(python: Path, root: Path) -> list[tuple[str, str, list[str]]]:
    frames = []

    def run(*args, code=0):
        result = subprocess.run(
            [
                str(python),
                "-I",
                "-m",
                "contextdocket",
                "--project",
                str(root),
                "--json",
                *args,
            ],
            capture_output=True,
            timeout=60,
            check=False,
        )
        if result.returncode != code:
            raise RuntimeError(
                f"{args[0]} returned {result.returncode}, expected {code}"
            )
        data = json.loads(result.stdout)
        assert data["generator_version"] == "0.1.0"
        return data

    (root / "app.py").write_text(
        "def total(values):\n    return sum(values)\n", encoding="utf-8"
    )
    (root / "settings.py").write_text("LIMIT = 10\n", encoding="utf-8")
    initialized = run("init", "--name", "Launch demo")
    scanned = run("scan")
    frames.append(
        (
            "Initialize and scan",
            "contextdocket --json init && contextdocket --json scan",
            [
                f"project = {initialized['project']}",
                f"created = {str(initialized['created']).lower()}",
                f"files = {scanned['files']}",
                f"Git state = {scanned['git']['state']}",
            ],
        )
    )
    request = run("task", "add", "Add CSV export", "--file", "export.py")
    task = request["id"]
    criterion = run(
        "task", "criterion", "add", task, "--type", "file_exists", "--path", "export.py"
    )
    updated = run("task", "update", task, "--status", "reported_complete")
    frames.append(
        (
            "Register reported work",
            f"contextdocket --json task update {task} --status reported_complete",
            [
                f"task = {task}",
                f"title = {request['title']}",
                f"criterion = {criterion['criteria'][0]['type']}",
                f"reported status = {updated['status']}",
            ],
        )
    )
    rule = run("lock", "add", "Keep approved limit", "--path", "settings.py")
    run("snapshot", "create", "--name", "Before edit")
    (root / "settings.py").write_text("LIMIT = 20\n", encoding="utf-8")
    checked = run("verify", "--task", task, code=1)["checks"][0]
    frames.append(
        (
            "Check the evidence",
            f"contextdocket --json verify --task {task}",
            [
                f"{task} status = {checked['status']}",
                f"{task} verification = {checked['verification']}",
                f"failed acceptance conditions = {checked['counts']['failed']}",
            ],
        )
    )
    locked = run("lock", "check", code=3)
    changed = locked["rules"][0]
    frames.append(
        (
            "Detect a protected edit",
            "contextdocket --json lock check",
            [
                f"rule = {rule['id']}",
                f"path = {changed['relative_path']}",
                f"result = {changed['result']}",
                f"changed rules = {locked['summary']['changed']}",
            ],
        )
    )
    args = ("handoff", "--target", "codex", "--task", task)
    preview = run(*args, "--preview")
    model = json.loads(preview["files"]["PROJECT_STATE.json"])
    assert checked["verification"] == model["tasks"][0]["verification"]
    record = run(*args, "--approve-digest", preview["approve_digest"])
    history = run("history", "show", record["handoff_id"])
    assert record["saved"] and set(history["file_status"].values()) == {"intact"}
    markdown = preview["files"]["HANDOFF.md"]
    frames.append(
        (
            "Review both handoff formats",
            f"contextdocket --json handoff --target codex --task {task} --preview",
            [
                f"Markdown first line: {markdown.splitlines()[0]}",
                f"JSON target = {model['export_settings']['target']}",
                f"JSON verification = {model['tasks'][0]['verification']}",
                f"JSON changed rules = {model['constraints']['summary']['changed']}",
            ],
        )
    )
    frames.append(
        (
            "Save the reviewed files",
            "contextdocket --json history show " + record["handoff_id"],
            [
                f"Saved = {str(record['saved']).lower()}",
                *[
                    f"{name} = {state}"
                    for name, state in history["file_status"].items()
                ],
            ],
        )
    )
    return frames


def render(stage, index: int, total: int) -> Image.Image:
    title, command, output = stage
    image = Image.new("RGB", (1120, 430), "#101722")
    draw = ImageDraw.Draw(image)
    label = font("consola.ttf", 17, "DejaVuSansMono.ttf")
    heading = font("segoeuib.ttf", 34, "DejaVuSans-Bold.ttf")
    mono = font("consola.ttf", 20, "DejaVuSansMono.ttf")
    draw.rounded_rectangle(
        (26, 25, 1094, 405), radius=17, fill="#172130", outline="#3b4a5d", width=2
    )
    draw.text((55, 45), "CONTEXTDOCKET / terminal", font=label, fill=MUTED)
    draw.text((1017, 45), f"{index}/{total}", font=label, fill=BLUE)
    draw.line((55, 78, 1065, 78), fill="#3b4a5d", width=1)
    draw.text((55, 102), title, font=heading, fill=INK)
    draw.text((55, 169), "$ " + command, font=mono, fill=BLUE)
    for row, line in enumerate(output):
        color = (
            AMBER
            if "failed" in line or "modified" in line
            else GREEN
            if "intact" in line
            else INK
        )
        draw.text((81, 219 + row * 30), line, font=mono, fill=color)
    draw.text(
        (55, 365),
        "Selected CLI fields  /  synthetic Python project  /  v0.1.0",
        font=label,
        fill=MUTED,
    )
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="contextdocket-launch-") as scratch:
        frames = capture(args.python.resolve(strict=True), Path(scratch).resolve())
    images = [render(stage, i, len(frames)) for i, stage in enumerate(frames, 1)]
    images[0].save(
        args.out / "cli-demo.gif",
        save_all=True,
        append_images=images[1:],
        duration=[3000, 3000, 4300, 4000, 5000, 4300],
        loop=0,
        optimize=True,
    )
    transcript = "\n\n".join(
        f"{title}\n$ {command}\n" + "\n".join(output)
        for title, command, output in frames
    )
    (args.out / "demo-transcript.txt").write_text(transcript + "\n", encoding="utf-8")
    print(transcript)


if __name__ == "__main__":
    main()
