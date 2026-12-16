"""Limited pattern searches, inert external reports and consent-gated pytest."""

import json
import os
import platform
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from xml.etree import ElementTree

from .core import now
from .privacy import Problem, excluded, guard


def match(
    text: str, expression: str, mode: str, ignore_case: bool
) -> tuple[str, int | None]:
    if not expression or "[REDACTED" in expression:
        return "error", None
    if mode == "regex":
        if (
            len(expression) > 128
            or len(text.encode()) > 262144
            or re.search(r"[(){}|]|\\[1-9]", expression)
            or expression.count("*") + expression.count("+") > 3
        ):
            return "error", None
        script = """import json,re,sys
pattern,text,fold=json.loads(sys.stdin.buffer.read())
match=re.search(pattern,text,re.I if fold else 0)
print(match.start() if match else -1)"""
        try:
            done = subprocess.run(
                [sys.executable, "-I", "-S", "-c", script],
                input=json.dumps([expression, text, ignore_case]).encode(),
                capture_output=True,
                timeout=1,
                shell=False,
                env=minimal(),
            )
            if done.returncode:
                return "error", None
            index = int(done.stdout)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            return "error", None
    else:
        index = (
            text.casefold().find(expression.casefold())
            if ignore_case
            else text.find(expression)
        )
    passed = (index >= 0) != (mode == "absent")
    return ("passed" if passed else "failed"), (
        text.count("\n", 0, index) + 1 if index >= 0 else None
    )


def junit(data: bytes) -> dict:
    try:
        text = data.decode("utf-8-sig")
        if len(data) > 1048576 or "\0" in text or "<!" in text:
            raise Problem("bad_xml")
        doc = ElementTree.fromstring(text)
        if doc.tag not in ("testsuite", "testsuites"):
            raise Problem("bad_xml")
    except (ValueError, ElementTree.ParseError):
        raise Problem("bad_xml") from None
    counts = dict(passed=0, failed=0, skipped=0)
    for case in doc.iter("testcase"):
        key = (
            "failed"
            if case.find("failure") is not None or case.find("error") is not None
            else "skipped"
            if case.find("skipped") is not None
            else "passed"
        )
        counts[key] += 1
    return {
        **counts,
        "origin": "imported",
        "environment": "unknown",
        "exit_code": None,
        "collected_at": now(),
        "outcome": "pending",
        "reason": "external_unverified",
    }


def minimal() -> dict:
    env = {
        k: os.environ[k]
        for k in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR")
        if k in os.environ
    }
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", NO_COLOR="1")
    return env


def pytest_run(
    root: Path,
    path: str,
    approve: Callable,
    timeout: int = 30,
    cap: int = 262144,
    selector: str | None = None,
) -> dict:
    if selector and not re.fullmatch(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)?", selector):
        raise Problem("bad_criterion")
    if (
        excluded(path, [])
        or not path.endswith(".py")
        or "::" in path
        or not 1 <= timeout <= 120
    ):
        raise Problem("bad_criterion")
    guard(root, root / path)
    target = path + ("::" + selector if selector else "")
    argv = [
        sys.executable,
        "-I",
        "-B",
        "-m",
        "pytest",
        "-q",
        "-s",
        "-p",
        "no:cacheprovider",
        "--tb=no",
        "--disable-warnings",
        "--color=no",
        "--confcutdir=.",
        "--rootdir=.",
        "-c",
        os.devnull,
        "--",
        "./" + target,
    ]
    info = {
        "name": target,
        "origin": "not_run",
        "collected_at": now(),
        "environment": platform.system() + " Python " + platform.python_version(),
        "exit_code": None,
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "outcome": "pending",
        "reason": "approval_required",
    }
    if not approve(tuple(argv), root, timeout, cap):
        return info
    guard(root, root / path)
    info.update(origin="observed", collected_at=now(), reason="no_result")
    env = minimal()
    output = bytearray()
    overflow = threading.Event()
    with subprocess.Popen(
        argv,
        cwd=root,
        env=env,
        shell=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
    ) as proc:

        def drain():
            while chunk := proc.stdout.read(8192):
                if len(output) + len(chunk) > cap:
                    overflow.set()
                    proc.kill()
                    return
                output.extend(chunk)

        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            info.update(outcome="error", reason="timeout")
        reader.join(timeout=1)
        info["exit_code"] = proc.returncode
        if overflow.is_set() or reader.is_alive():
            info.update(outcome="error", reason="output_limit")
        if info["outcome"] == "error":
            return info
    lines = output.decode("utf8", "replace").strip().splitlines()
    summary = lines[-1] if lines else ""
    for count, key in re.findall(
        r"(\d{1,8}) (passed|failed|skipped|errors?|xfailed|xpassed)\b", summary
    ):
        field = key if key in info else "skipped" if key.startswith("x") else "failed"
        info[field] += int(count)
    if info["exit_code"] == 1 and info["failed"]:
        info.update(outcome="failed", reason="test_failure")
    elif info["exit_code"] == 4 and selector:
        info.update(reason="target_not_collected")
    elif info["exit_code"] not in (0, 5):
        info.update(outcome="error", reason="runner_error")
    elif info["skipped"]:
        info.update(outcome="skipped", reason="skipped")
    elif info["exit_code"] == 0 and info["passed"] and not info["failed"]:
        info.update(outcome="passed", reason="pytest_exit_and_summary")
    return info
