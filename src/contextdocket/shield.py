"""Local, bounded best-effort detection. Never retain matched data in reports."""

import json
import re
from dataclasses import dataclass
from urllib.parse import unquote

# Rule identifiers stay independent of service-specific token formats.
RULES = {
    "anthropic": ("API_KEY", r"sk-ant-[\w-]{6,}"),
    "openai": ("API_KEY", r"(?<![a-z])sk-(?!ant-)[\w-]{6,}"),
    "google": ("API_KEY", r"AIza[\w-]{8,}"),
    "github": ("TOKEN", r"(?:gh[pousr]_|github_pat_)[\w-]{6,}"),
    "gitlab": ("TOKEN", r"gl(?:pat|rt|cbt|ptt|ft)-[\w-]{6,}"),
    "aws": ("API_KEY", r"(?:AKIA|ASIA)[A-Z0-9]{12,}"),
    "slack": ("TOKEN", r"xox[baprs]-[\w-]{6,}"),
    "stripe": ("API_KEY", r"(?:sk|rk|pk)_(?:live|test)_[\w-]{6,}"),
    "generic_key": ("API_KEY", r"(?<![a-z])sk_(?!(?:live|test)_)[\w-]{6,}"),
    "bearer": ("TOKEN", r"\b(?:Bearer|Basic)[ \t]+[A-Za-z0-9_+./=~-]+"),
    "jwt": ("TOKEN", r"eyJ[\w-]+\.[\w-]+\.[\w-]+"),
    "url": ("CONNECTION_STRING", r"[a-z][a-z0-9+.-]{0,24}://[^\s/'\"@]+@[^\s'\"]+"),
    "pem": ("PRIVATE_KEY", r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----"),
}
COMPILED = [(key, kind, re.compile(expr, re.I)) for key, (kind, expr) in RULES.items()]
FIELD = r"(?:aws[_-]?secret[_-]?access[_-]?key|(?:aws[_-]?)?access[_-]?key(?:[_-]?id)?|api[_ -]?key|password|passwd|pwd|(?:client[_-]?)?secret|private[_-]?key|(?:access[_-]?|refresh[_-]?|auth[_-]?|id[_-]?)?token|authorization|database[_-]?url|credentials?)"
ASSIGN = re.compile(rf"""(?i)({FIELD})["']?[ \t]*[:=][ \t]*""")
KEY = re.compile(rf"(?i){FIELD}$")
MASK = re.compile(r"\[REDACTED(?::[A-Z_]+)?\]")
PLACEHOLDER = re.compile(
    r"(?i)(?:null|none|true|false|changeme|redacted|your[_-](?:api[_-]?)?(?:key|password|token)(?:_here)?|<[\w-]+>|\$\{[\w-]+\}|\*{3,}|x{4,})"
)
ESCAPE = re.compile(r"\\u([a-fA-F0-9]{4})|\\x([a-fA-F0-9]{2})")
SUSPICIOUS = re.compile(
    rf"(?i)(?:--{FIELD}[ \t]+\S+|(?:{FIELD})[ \t]+(?:is[ \t]+)?(?=[^\s]*[0-9_./+-])\S{{5,}})"
)
MAX_TEXT = 2**21


@dataclass(frozen=True)
class Hit:
    rule: str
    kind: str
    status: str = "detected"


def category(key: str) -> str:
    key = re.sub("[ _-]", "", key.lower())
    if key.endswith(("password", "passwd", "pwd")):
        return "PASSWORD"
    if key.endswith(("token", "authorization")):
        return "TOKEN"
    if key.endswith("databaseurl"):
        return "CONNECTION_STRING"
    if key.endswith("privatekey"):
        return "PRIVATE_KEY"
    if key.endswith(("apikey", "accesskey", "accesskeyid")):
        return "API_KEY"
    return "SENSITIVE_VALUE"


def marker(kind: str) -> str:
    return f"[REDACTED:{kind}]"


def decoded(text: str) -> str:
    for _ in range(3):
        new = unquote(text) if "%" in text else text
        if "\\" in new:
            new = (
                ESCAPE.sub(lambda m: chr(int(m[1] or m[2], 16)), new)
                .replace(r"\"", '"')
                .replace(r"\/", "/")
            )
        if new == text:
            break
        text = new
    return text


def inspect_line(line: str) -> tuple[str, list[Hit]]:
    if len(line) > MAX_TEXT:
        raise ValueError("size")
    visible = decoded(line)
    hits = []
    spans = []
    for key, kind, pattern in COMPILED:
        for m in pattern.finditer(visible):
            hits.append(Hit(key, kind))
            spans.append((m.start(), m.end(), kind))
            if len(hits) > 256:
                return marker("SENSITIVE_VALUE"), hits
    for match in ASSIGN.finditer(visible):
        if max(len(hits), len(spans)) >= 256:
            return marker("SENSITIVE_VALUE"), hits
        kind = category(match[1])
        start = match.end()
        quote = visible[start : start + 1]
        if quote in ('"', "'"):
            start += 1
            end = visible.find(quote, start)
            if end < 0 or "\\" in visible[start:end]:
                hits.append(Hit("ambiguous", kind, "suspected"))
                return marker(kind), hits
        else:
            masked = MASK.match(visible, start)
            if masked and (
                masked.end() == len(visible) or visible[masked.end()] in " ,;}#"
            ):
                continue
            value = re.compile(r"[^,;\r\n#]*").match(visible, start)[0].rstrip()
            end = start + len(value)
        raw = visible[start:end]
        if (
            quote not in ("'", '"')
            and end < len(visible)
            and visible[end] in "#,;"
            and not visible[:end].endswith(" ")
            and not ASSIGN.search(visible, end)
        ):
            return marker(kind), hits + [Hit("ambiguous", kind, "suspected")]
        if MASK.fullmatch(raw):
            continue
        status = (
            "placeholder"
            if (PLACEHOLDER.fullmatch(raw) or (not raw and quote in ("'", '"')))
            else "detected"
        )
        if not raw and not quote or raw in ("|", ">", "[", "{"):
            status = "suspected"
        if not any(k == kind and start <= a and b <= end for a, b, k in spans):
            hits.append(Hit("assignment", kind, status))
        if status != "placeholder":
            spans.append((start, end, kind))
        if len(hits) > 256:
            return marker("SENSITIVE_VALUE"), hits
    if not spans and not hits and SUSPICIOUS.search(visible):
        return marker("SENSITIVE_VALUE"), [
            Hit("possible_value", "SENSITIVE_VALUE", "suspected")
        ]
    if not spans:
        return line, hits
    if visible != line:
        return marker(spans[0][2]), hits
    # Merge overlaps (e.g. a known token inside an assignment).
    merged = []
    for a, b, k in sorted(spans, key=lambda s: (s[0], -s[1])):
        if merged and a < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b, k])
    output = []
    offset = 0
    for a, b, k in merged:
        output.extend((line[offset:a], marker(k)))
        offset = b
    output.append(line[offset:])
    return "".join(output), hits


def risky(text: str) -> bool:
    return any(h.status != "placeholder" for h in inspect_line(text)[1])


def mask_text(text: str) -> str:
    if len(text) > MAX_TEXT:
        raise ValueError("size")
    if not text:
        return text
    if text.lstrip().startswith(("{", "[")) and not MASK.fullmatch(text):
        try:
            obj = json.loads(text)
        except (ValueError, RecursionError):
            pass
        else:
            if isinstance(obj, (dict, list)):
                safe = protect(obj)
                if safe != obj or any(risky(line) for line in text.splitlines()):
                    return json.dumps(safe, ensure_ascii=False)
                return text
    result = []
    private = False
    continuation = False
    block_indent = None
    for raw in text.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        masked, hits = inspect_line(line)
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if not line.strip() or indent > block_indent:
                masked = marker("SENSITIVE_VALUE")
            else:
                block_indent = None
        if any(h.rule == "assignment" for h in hits) and re.search(
            r"[:=]\s*(?:[|>][-+]?)?\s*$", line
        ):
            block_indent = indent
        private = private or any(h.rule == "pem" for h in hits)
        if private:
            masked = "[REDACTED]" if "-----END " in line else marker("PRIVATE_KEY")
            if "-----END " in line and "PRIVATE KEY-----" in line:
                private = False
        elif continuation:
            masked = marker("SENSITIVE_VALUE")
        continuation = (continuation and not line.strip()) or any(
            h.status == "suspected" and h.rule != "possible_value" for h in hits
        )
        result.append(masked + raw[len(line) :])
    return "".join(result)


def protect(obj, depth: int = 0, *, counts: bool = False):
    if depth > 40:
        raise ValueError("depth")
    if isinstance(obj, dict):
        safe = {}
        for key, value in obj.items():
            if not isinstance(key, str):
                raise ValueError("key")
            name = mask_text(key)
            if name in safe:
                raise ValueError("collision")
            if (
                not (counts and type(value) is int)
                and KEY.search(decoded(key))
                and value is not None
                and not isinstance(value, bool)
            ):
                if not (
                    isinstance(value, str)
                    and (PLACEHOLDER.fullmatch(value) or MASK.fullmatch(value))
                ):
                    value = marker(category(decoded(key)))
            safe[name] = protect(value, depth + 1, counts=key == "counts")
        return safe
    if isinstance(obj, (list, tuple)):
        return [protect(x, depth + 1) for x in obj]
    if isinstance(obj, str):
        return mask_text(obj)
    if obj is None or isinstance(obj, (int, float, bool)):
        return obj
    raise ValueError("unsupported")


def serialize(data) -> str:
    return json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True)


def final_check(
    data,
    *,
    format: str = "json",
    filename: str | None = None,
    metadata: dict | None = None,
) -> dict:
    """Only allowed=True results contain a payload. No writes, clipboard or network."""
    try:
        if format not in ("json", "text", "markdown"):
            raise ValueError("format")
        if filename is not None:
            from .privacy import excluded

            if "/" in filename or excluded(filename, []) or risky(filename):
                raise ValueError("filename")
        if format == "json" and isinstance(data, str):
            data = json.loads(data)
        if format != "json" and not isinstance(data, str):
            raise ValueError("text")
        safe = protect(data)
        meta = protect(metadata or {})
        payload = serialize(safe) if format == "json" else safe
        if len(payload.encode()) > 8 * 1024 * 1024:
            raise ValueError("limit")
        inspected = json.loads(payload) if format == "json" else payload
        if (
            inspected != safe
            or protect(inspected) != inspected
            or protect(meta) != meta
            or any(risky(line) for line in payload.splitlines())
            or risky(serialize(meta))
        ):
            raise ValueError("residual")
        return {
            "allowed": True,
            "payload": payload,
            "filename": filename,
            "metadata": meta,
            "masked": safe != data or meta != (metadata or {}),
            "limits": "known_patterns_only",
        }
    except Exception:
        return {"allowed": False, "reason": "unsafe_or_inspection_failed"}
