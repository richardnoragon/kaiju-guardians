#!/usr/bin/env python3
"""Extract UI strings and generate localization placeholder files."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVENT_LOG_PATH = PROJECT_ROOT / "reports" / "ux" / "telemetry" / "test_run_events.log"
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "assets" / "data" / "localization"
DEFAULT_SOURCE_DIRS: Sequence[Path] = (
    PROJECT_ROOT / "src" / "kaiju_guardians" / "ui",
    PROJECT_ROOT / "src" / "kaiju_guardians" / "gameplay" / "tutorial",
    PROJECT_ROOT / "src" / "kaiju_guardians" / "qa" / "feedback",
)
DEFAULT_LANGUAGES: Sequence[str] = ("en", "es", "fr", "de", "ja")
SOURCE_LANGUAGE = "en"

STRING_KEYWORDS = {
    "text",
    "html_text",
    "title",
    "label",
    "heading",
    "message",
    "tooltip",
    "placeholder",
    "caption",
}

ATTRIBUTE_METHODS = {
    "set_text",
    "set_title",
    "set_label",
    "set_message",
    "set_placeholder",
    "set_tooltip",
}


@dataclass(frozen=True)
class ExtractedString:
    text: str
    path: Path
    line: int
    context: str


def _json_safe(value: object) -> object:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return str(value)


def _write_event(event: str, **details: object) -> None:
    EVENT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, object] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
    }
    for key, value in sorted(details.items()):
        payload[str(key)] = _json_safe(value)
    EVENT_LOG_PATH.open("a", encoding="ascii").write(
        json.dumps(payload, ensure_ascii=True) + "\n"
    )


def _iter_python_files(source_dirs: Sequence[Path]) -> Iterable[Path]:
    for directory in source_dirs:
        for path in directory.rglob("*.py"):
            if path.is_file():
                yield path


def _constant_string(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


class UIStringExtractor(ast.NodeVisitor):
    def __init__(self, filename: Path) -> None:
        self.filename = filename
        self.results: List[ExtractedString] = []

    def visit_Call(self, node: ast.Call) -> None:  # noqa: D401
        for keyword in node.keywords:
            if keyword.arg in STRING_KEYWORDS:
                value = _constant_string(keyword.value)
                if value:
                    self.results.append(
                        ExtractedString(
                            value,
                            self.filename,
                            keyword.value.lineno,
                            f"keyword:{keyword.arg}",
                        )
                    )
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr in ATTRIBUTE_METHODS
            and node.args
        ):
            value = _constant_string(node.args[0])
            if value:
                self.results.append(
                    ExtractedString(
                        value,
                        self.filename,
                        node.args[0].lineno,
                        f"method:{node.func.attr}",
                    )
                )
        self.generic_visit(node)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:40].rstrip("_") or "string"


def _make_key(text: str) -> str:
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    slug = _slugify(text)
    return f"{slug}_{digest}"


def _gather_strings(
    source_dirs: Sequence[Path],
) -> Dict[str, List[ExtractedString]]:
    collected: Dict[str, List[ExtractedString]] = {}
    for path in _iter_python_files(source_dirs):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):  # pragma: no cover - guarded externally
            continue
        visitor = UIStringExtractor(path)
        visitor.visit(tree)
        for item in visitor.results:
            collected.setdefault(item.text, []).append(item)
    return collected


def _load_existing_strings(path: Path) -> Dict[str, str]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if isinstance(raw, dict) and "strings" in raw and isinstance(raw["strings"], dict):
        return {str(k): str(v) for k, v in raw["strings"].items()}
    if isinstance(raw, dict):
        return {str(k): str(v) for k, v in raw.items()}
    return {}


def _build_catalog(
    entries: Dict[str, List[ExtractedString]],
    languages: Sequence[str],
    timestamp: str,
    catalog_path: Path,
) -> None:
    catalog_entries = []
    for text, contexts in sorted(entries.items(), key=lambda item: item[0].lower()):
        key = _make_key(text)
        serialized_contexts = []
        for context in sorted(contexts, key=lambda ctx: (str(ctx.path), ctx.line)):
            serialized_contexts.append(
                {
                    "file": str(context.path.relative_to(PROJECT_ROOT)),
                    "line": context.line,
                    "usage": context.context,
                }
            )
        catalog_entries.append(
            {
                "key": key,
                "text": text,
                "occurrences": len(contexts),
                "contexts": serialized_contexts,
            }
        )
    catalog = {
        "generated_at": timestamp,
        "source_language": SOURCE_LANGUAGE,
        "languages": list(languages),
        "total_strings": len(catalog_entries),
        "entries": catalog_entries,
    }
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def _write_language_files(
    entries: Dict[str, List[ExtractedString]],
    languages: Sequence[str],
    timestamp: str,
    output_root: Path,
) -> None:
    for language in languages:
        locale_dir = output_root / language
        locale_dir.mkdir(parents=True, exist_ok=True)
        target_path = locale_dir / "ui_strings.json"
        existing = _load_existing_strings(target_path)
        strings: Dict[str, str] = {}
        for text in sorted(entries, key=lambda value: value.lower()):
            key = _make_key(text)
            if language == SOURCE_LANGUAGE:
                strings[key] = text
                continue
            previous = existing.get(key)
            if previous and not previous.startswith(f"[TODO {language}]"):
                strings[key] = previous
            else:
                strings[key] = f"[TODO {language}] {text}"
        payload = {
            "_meta": {
                "generated_at": timestamp,
                "language": language,
                "source_language": SOURCE_LANGUAGE,
                "entry_count": len(strings),
            },
            "strings": strings,
        }
        target_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Extract UI text literals and emit localization placeholder files."
        ),
    )
    parser.add_argument(
        "--source",
        action="append",
        help=("Directory to scan for UI strings (can be provided " "multiple times)."),
    )
    parser.add_argument(
        "--output-dir",
        help=(
            "Root directory for generated localization files "
            "(defaults to assets/data/localization)."
        ),
    )
    parser.add_argument(
        "--languages",
        nargs="+",
        help="Language codes to generate (default: en es fr de ja).",
    )
    parser.add_argument(
        "--catalog",
        help=(
            "Optional path for the catalog JSON "
            "(defaults to <output>/ui_catalog.json)."
        ),
    )
    return parser.parse_args()


def _normalize_languages(raw: Optional[Sequence[str]]) -> List[str]:
    if not raw:
        return list(DEFAULT_LANGUAGES)
    seen: set[str] = set()
    result: List[str] = []
    for code in raw:
        normalized = code.lower().strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    if SOURCE_LANGUAGE not in seen:
        result.insert(0, SOURCE_LANGUAGE)
        seen.add(SOURCE_LANGUAGE)
    return result


def _resolve_sources(raw_sources: Optional[Sequence[str]]) -> List[Path]:
    if not raw_sources:
        return [path for path in DEFAULT_SOURCE_DIRS if path.exists()]
    resolved = []
    for item in raw_sources:
        candidate = (
            (PROJECT_ROOT / item).resolve()
            if not Path(item).is_absolute()
            else Path(item)
        )
        if not candidate.exists():
            raise SystemExit(f"Source directory not found: {candidate}")
        resolved.append(candidate)
    return resolved


def _run() -> None:
    args = _parse_args()
    languages = _normalize_languages(args.languages)
    sources = _resolve_sources(args.source)
    output_root = (
        Path(args.output_dir).resolve() if args.output_dir else DEFAULT_OUTPUT_ROOT
    )
    catalog_path = (
        Path(args.catalog).resolve()
        if args.catalog
        else output_root / "ui_catalog.json"
    )

    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        output_relative = output_root.relative_to(PROJECT_ROOT)
        output_str = str(output_relative)
    except ValueError:
        output_str = str(output_root)

    _write_event(
        "localization_extract_started",
        languages=languages,
        sources=[str(path.relative_to(PROJECT_ROOT)) for path in sources],
        output=output_str,
    )

    entries = _gather_strings(sources)
    file_count = sum(1 for _ in _iter_python_files(sources))
    _write_event(
        "localization_strings_collected",
        string_count=len(entries),
        file_count=file_count,
    )

    _build_catalog(entries, languages, timestamp, catalog_path)
    _write_language_files(entries, languages, timestamp, output_root)

    _write_event(
        "localization_extract_completed",
        string_count=len(entries),
        languages=languages,
        output=output_str,
    )


def main() -> None:
    _run()


if __name__ == "__main__":
    main()
