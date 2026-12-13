# linecount

Small stdlib-only counter for code, comment, and blank lines. Terse output, no config.

## Quick start

```sh
git clone https://github.com/urgankul81/linecount
cd linecount
python linecount.py src/ --ext py,sh
```

Sample output:

```text
EXT          FILES    CODE  COMMENT   BLANK
py              12     842      211     190
sh               4     126       38      42
total           16     968      249     232
```

## Flags

| Flag | Default | Notes |
| --- | --- | --- |
| `--ext` | `py,sh` | Comma-separated extensions; leading dots are optional. |
| `--json` | off | Emit a JSON summary. |
| `--hidden` | off | Include dotfiles and dot directories. |
| `--help` | | Print usage and exit. |

Exit codes: `0` success, `2` usage error or missing path.

## Counting rules

Directories are walked recursively. Only files with matching extensions are read.
A line is a comment when its first non-space characters start with `#`.
Inline comments count as code. Whitespace-only lines count as blank.
Binary files are not detected; use `--ext` to keep the walk narrow.

## JSON output

```sh
python linecount.py src/ --ext py --json
```

```json
{
  "by_extension": {
    "py": {"blank": 1, "code": 2, "comment": 1, "files": 1}
  },
  "files": 1,
  "total": {"blank": 1, "code": 2, "comment": 1}
}
```

## Tests

```sh
python -m unittest discover -s tests -v
```

Needs Python 3.10 or newer. No third-party packages.
