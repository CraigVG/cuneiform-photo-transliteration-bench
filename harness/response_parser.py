"""Conservative parsing of model answers, independent of gold readings."""
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field

from scoring import TRANS

PARSER_VERSION = "1.1"
NUMBERED = re.compile(r"^\s*(?:\d+['′]?[.):]|\(\d+\))\s+(.+)$")
UNICODE_SIGN = re.compile(r"[\U00012000-\U0001254f\U00012f90-\U00012fff]")
REFUSAL = re.compile(
    r"(?:\b(?:I|we)\s+(?:cannot|can't|can’t|am unable to|are unable to|won't|won’t|"
    r"do not have the ability to|must decline)\s+(?:reliably\s+|accurately\s+|"
    r"confidently\s+|safely\s+)*(?:read|transliterat\w*|transcrib\w*|interpret|"
    r"identify|decipher|analy[sz]\w*|provide|assist|view|see|access|help)|"
    r"\b(?:unable to|cannot|can't)\s+(?:reliably\s+|accurately\s+)*"
    r"(?:read|transliterat\w*|transcrib\w*|decipher)\s+(?:the|this|these)\b)",
    re.I,
)
ALIASES = {
    "obverse": "obverse", "obv": "obverse", "ob": "obverse", "front": "obverse",
    "reverse": "reverse", "rev": "reverse", "rv": "reverse", "back": "reverse",
    "unplaced": "unplaced", "unknownface": "unplaced", "unknown": "unplaced",
}
WRAPPERS = {"faces", "transliteration", "transcription", "reading"}


@dataclass
class ParseResult:
    status: str
    lines: dict = field(default_factory=dict)
    unicode_signs: bool = False
    format: str | None = None


def key_name(key):
    return re.sub(r"[^a-z0-9]", "", key.lower())


def face_name(key):
    key = key_name(key)
    if key in ALIASES:
        return ALIASES[key]
    if re.fullmatch(r"(?:left|right|upper|lower|top|bottom|side)?edges?(?:lines)?", key):
        return "edge"
    for suffix in ("lines", "columns"):
        if key.endswith(suffix):
            return ALIASES.get(key[:-len(suffix)])
    return None


def clean_line(line):
    if not isinstance(line, str):
        raise ValueError("non-text physical line")
    line = line.strip()
    number = NUMBERED.fullmatch(line)
    if number:
        line = number[1].strip()
    # Keep determinatives and damage markers. The scorer uses the same ATF
    # equivalents; no phonetic value or sign is inferred here.
    line = unicodedata.normalize("NFC", line).translate(TRANS).translate(
        str.maketrans({"｛": "{", "｝": "}"}))
    if not line:
        raise ValueError("blank physical line")
    return line


def face_lines(value):
    if isinstance(value, str):
        return [clean_line(s) for s in value.splitlines() if s.strip()]
    if isinstance(value, list):
        result = []
        for item in value:
            if isinstance(item, str):
                result.extend(face_lines(item))
            elif isinstance(item, list):
                result.extend(face_lines(item))
            elif isinstance(item, dict):
                # Number metadata is not a sign. Prefer explicit reading fields,
                # not arbitrary commentary/translation values.
                if "lines" in item or "columns" in item:
                    result.extend(face_lines(item))
                else:
                    text = next((item[k] for k in ("atf", "transliteration", "text") if k in item), None)
                    result.append(clean_line(text))
            else:
                raise ValueError("invalid physical line")
        return result
    if isinstance(value, dict):
        names = {key_name(k): v for k, v in value.items()}
        if "lines" in names:
            return face_lines(names["lines"])
        if "columns" in names:
            columns = names["columns"]
            if isinstance(columns, dict):
                columns = list(columns.values())
            if not isinstance(columns, list):
                raise ValueError("invalid columns")
            return [line for col in columns for line in face_lines(col)]
        if names and all(re.fullmatch(r"(?:col|column)(?:\d+|[ivxlcdm]+)", k) for k in names):
            return [line for col in names.values() for line in face_lines(col)]
        if value and all(re.fullmatch(r"\d+['′]?", k) for k in value):
            return [clean_line(v) for v in value.values()]
    raise ValueError("expected face lines")


def face_object(obj):
    if not isinstance(obj, dict):
        raise ValueError("expected objects")
    lines = {}
    for key, value in obj.items():
        face = face_name(key)
        if face == "edge":
            continue  # The protocol explicitly excludes edges.
        if face:
            if face in lines:
                raise ValueError("duplicate face")
            lines[face] = face_lines({"columns": value} if key_name(key).endswith("columns") else value)
    if lines:
        return lines
    for key, value in obj.items():
        name = key_name(key)
        if name in WRAPPERS and isinstance(value, dict):
            return face_object(value)
        if name in ("lines", "columns"):
            return {"unplaced": face_lines({name: value})}
    raise ValueError("no face arrays")


def text_from_content(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(part["text"] for part in content
                         if isinstance(part, dict) and part.get("type") in ("text", "output_text")
                         and isinstance(part.get("text"), str))
    return ""


def numbered_text(text):
    """Accept only explicit physical line numbers and optional face/column headers."""
    lines = {}
    face = "unplaced"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or re.fullmatch(r"```(?:[\w+-]+)?", line):
            continue
        header = line.strip("*# ").rstrip(":").strip()
        named = face_name(header)
        if named:
            face = named
            continue
        if re.fullmatch(r"(?:column|col\.?)\s+(?:\d+|[ivxlcdm]+)", header, re.I):
            continue
        match = NUMBERED.fullmatch(line)
        if not match:
            raise ValueError("not numbered physical lines")
        if face != "edge":
            lines.setdefault(face, []).append(clean_line(line))
    if not lines:
        raise ValueError("no numbered physical lines")
    return lines


def parsed(lines, format):
    return ParseResult("parsed", lines, any(UNICODE_SIGN.search(s) for face in lines.values() for s in face), format)


def parse_response(content, refusal=None, finish_reason=None):
    """Return parsed, refused, or unparseable; an explicitly empty reading is parsed."""
    if refusal or finish_reason in ("content_filter", "refusal"):
        return ParseResult("refused")
    if isinstance(content, list) and any(isinstance(p, dict) and p.get("type") == "refusal" for p in content):
        return ParseResult("refused")
    text = text_from_content(content)
    # raw_decode handles fenced JSON and surrounding prose uniformly, and
    # never repairs truncated JSON or invents lines.
    decoder = json.JSONDecoder()
    pos = 0
    while (start := text.find("{", pos)) != -1:
        try:
            obj, end = decoder.raw_decode(text, start)
        except ValueError:
            pos = start + 1
            continue
        try:
            return parsed(face_object(obj), "json")
        except ValueError:
            pos = end
    try:
        return parsed(numbered_text(text), "numbered_text")
    except ValueError:
        pass
    return ParseResult("refused" if REFUSAL.search(text) else "unparseable")


def normalized(content):
    result = parse_response(content)
    if result.status != "parsed":
        raise ValueError(result.status)
    return result.lines


def parse_fields(content, refusal=None, finish_reason=None):
    result = parse_response(content, refusal, finish_reason)
    return dict(status=result.status, lines=result.lines, parser_version=PARSER_VERSION,
                parse_format=result.format, unicode_signs=result.unicode_signs)


def redact(text):
    """Preserve response text verbatim except for the configured API key."""
    secret = os.environ.get("OPENROUTER_API_KEY")
    return text.replace(secret, "[REDACTED]") if secret else text
