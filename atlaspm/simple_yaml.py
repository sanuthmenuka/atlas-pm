from __future__ import annotations

from typing import Any


def safe_load(text: str) -> dict[str, Any]:
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return {}
    parsed, _ = _parse_block(lines, 0, _indent(lines[0]))
    return parsed if isinstance(parsed, dict) else {}


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _parse_block(lines: list[str], idx: int, indent: int):
    if idx >= len(lines):
        return {}, idx
    is_list = lines[idx].lstrip().startswith("- ")
    if is_list:
        out: list[Any] = []
        while idx < len(lines):
            line = lines[idx]
            line_indent = _indent(line)
            if line_indent < indent or not line.lstrip().startswith("- "):
                break
            if line_indent > indent:
                nested, idx = _parse_block(lines, idx, line_indent)
                out.append(nested)
                continue
            body = line.strip()[2:].strip()
            idx += 1
            if not body:
                nested, idx = _parse_block(lines, idx, indent + 2)
                out.append(nested)
            elif ":" in body and not body.startswith("{"):
                k, v = body.split(":", 1)
                out.append({k.strip(): _parse_scalar(v.strip())})
            else:
                out.append(_parse_scalar(body))
        return out, idx

    out: dict[str, Any] = {}
    while idx < len(lines):
        line = lines[idx]
        line_indent = _indent(line)
        if line_indent < indent:
            break
        if line_indent > indent:
            idx += 1
            continue
        stripped = line.strip()
        if ":" not in stripped:
            idx += 1
            continue
        key, rest = stripped.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        idx += 1
        if rest:
            out[key] = _parse_scalar(rest)
            continue
        if idx >= len(lines) or _indent(lines[idx]) <= indent:
            out[key] = {}
            continue
        nested, idx = _parse_block(lines, idx, indent + 2)
        out[key] = nested
    return out, idx


def _parse_scalar(raw: str) -> Any:
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part.strip()) for part in inner.split(",")]
    if raw.startswith("{") and raw.endswith("}"):
        inner = raw[1:-1].strip()
        if not inner:
            return {}
        out: dict[str, Any] = {}
        for part in inner.split(","):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            out[k.strip()] = _parse_scalar(v.strip())
        return out
    if raw.lower() in {"true", "false"}:
        return raw.lower() == "true"
    if raw.lower() in {"null", "none"}:
        return None
    if raw.isdigit():
        return int(raw)
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        return raw[1:-1]
    return raw
