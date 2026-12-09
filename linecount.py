#!/usr/bin/env python3
"""Count code, comment, and blank lines for selected file extensions."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, Iterator

COMMENT_PREFIXES = {
    "py": ("#",),
    "sh": ("#",),
    "bash": ("#",),
    "conf": ("#",),
    "yml": ("#",),
    "yaml": ("#",),
    "toml": ("#",),
}
DEFAULT_EXTENSIONS = "py,sh"


class LineStats:
    """Mutable counters for one text file or a group of files."""

    __slots__ = ("code", "comment", "blank")

    def __init__(self) -> None:
        self.code = 0
        self.comment = 0
        self.blank = 0

    def as_dict(self) -> dict[str, int]:
        return {"code": self.code, "comment": self.comment, "blank": self.blank}


def normalize_extension(value: str) -> str:
    ext = value.strip().lower()
    if ext.startswith("."):
        ext = ext[1:]
    if not ext or "/" in ext or "\\" in ext:
        raise ValueError(f"invalid extension: {value!r}")
    return ext


def parse_extensions(raw: str) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for part in raw.split(","):
        if not part.strip():
            continue
        ext = normalize_extension(part)
        if ext not in seen:
            seen.add(ext)
            result.append(ext)
    if not result:
        raise ValueError("at least one extension is required")
    return tuple(result)


def prefixes_for(extension: str) -> tuple[str, ...]:
    return COMMENT_PREFIXES.get(extension, ("#",))


def iter_files(root: Path, extensions: set[str], include_hidden: bool = False) -> Iterator[Path]:
    if root.is_file():
        if root.suffix.lstrip(".").lower() in extensions:
            yield root
        return
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if not include_hidden and any(part.startswith(".") for part in rel_parts):
            continue
        if path.suffix.lstrip(".").lower() in extensions:
            yield path


def count_text(text: str, prefixes: tuple[str, ...] = ("#",)) -> LineStats:
    stats = LineStats()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            stats.blank += 1
        elif any(stripped.startswith(prefix) for prefix in prefixes):
            stats.comment += 1
        else:
            stats.code += 1
    return stats


def count_file(path: Path, prefixes: tuple[str, ...]) -> LineStats:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return LineStats()
    return count_text(text, prefixes)


def scan_paths(
    paths: Iterable[Path],
    extensions: Iterable[str],
    include_hidden: bool = False,
) -> dict[str, object]:
    ext_set = set(extensions)
    totals = LineStats()
    by_extension: dict[str, dict[str, int]] = {}
    file_count = 0
    for root in paths:
        if not root.exists():
            raise FileNotFoundError(f"path not found: {root}")
        for path in iter_files(root, ext_set, include_hidden):
            ext = path.suffix.lstrip(".").lower()
            stats = count_file(path, prefixes_for(ext))
            totals.code += stats.code
            totals.comment += stats.comment
            totals.blank += stats.blank
            entry = by_extension.setdefault(
                ext,
                {"files": 0, "code": 0, "comment": 0, "blank": 0},
            )
            entry["files"] += 1
            entry["code"] += stats.code
            entry["comment"] += stats.comment
            entry["blank"] += stats.blank
            file_count += 1
    return {
        "files": file_count,
        "total": totals.as_dict(),
        "by_extension": dict(sorted(by_extension.items())),
    }


def format_table(summary: dict[str, object]) -> str:
    lines = [
        f"{'EXT':<10}{'FILES':>7}{'CODE':>8}{'COMMENT':>9}{'BLANK':>8}",
    ]
    by_extension = summary["by_extension"]
    if isinstance(by_extension, dict):
        for ext, item in by_extension.items():
            if not isinstance(item, dict):
                continue
            lines.append(
                f"{ext:<10}{item['files']:>7}{item['code']:>8}"
                f"{item['comment']:>9}{item['blank']:>8}"
            )
    total = summary["total"]
    if isinstance(total, dict):
        lines.append(
            f"{'total':<10}{summary['files']:>7}{total['code']:>8}"
            f"{total['comment']:>9}{total['blank']:>8}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linecount",
        description="Count code, comment, and blank lines for selected extensions.",
    )
    parser.add_argument("paths", nargs="+", type=Path, metavar="PATH")
    parser.add_argument(
        "--ext",
        default=DEFAULT_EXTENSIONS,
        help="comma-separated extensions (default: py,sh)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="emit JSON instead of a table",
    )
    parser.add_argument(
        "--hidden",
        action="store_true",
        help="include hidden files and directories",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        extensions = parse_extensions(args.ext)
        summary = scan_paths(args.paths, extensions, include_hidden=args.hidden)
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
        return 2
    if args.as_json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(format_table(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
