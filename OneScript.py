#!/usr/bin/env python3
"""
dir2txt.py - Directory to Text Converter (AI Review Edition)
"""

import sys
import argparse
import fnmatch
from pathlib import Path
from datetime import datetime


# =========================
# Supported file types
# =========================

DEFAULT_EXTENSIONS = [
    '.py', '.pyw', '.pyx',
    '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.vue',
    '.lua', '.luau',
    '.html', '.css',
    '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
    '.sh', '.bat', '.ps1',
    '.c', '.cpp', '.h', '.hpp',
    '.cs', '.java', '.kt', '.go', '.rs', '.php',
    '.md', '.txt',
]


SPECIAL_FILES = {
    "dockerfile",
    "makefile",
    "package.json",
    "tsconfig.json",
    "pyproject.toml",
    "go.mod",
    "cargo.toml",
    ".gitignore",
    ".env",
    ".env.example",
}


DEFAULT_EXCLUDE_DIRS = {
    '.git', '.svn', '.hg',
    '__pycache__',
    'node_modules',
    'venv', '.venv', 'env',
    '.idea', '.vscode',
    'dist', 'build', 'target',
}


def should_exclude(name: str, patterns: set) -> bool:
    name = name.lower()
    return any(fnmatch.fnmatch(name, p.lower()) for p in patterns)


# =========================
# Tree builder
# =========================

def build_tree(root: Path, include_exts, exclude_dirs, exclude_files, max_size_kb, max_files):
    tree = []
    files = []
    file_count = 0
    total_size = 0

    def walk(path: Path, prefix=""):
        nonlocal file_count, total_size

        try:
            entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            return

        filtered = []

        for entry in entries:
            name_lower = entry.name.lower()

            if entry.is_dir():
                if should_exclude(name_lower, exclude_dirs):
                    continue
                filtered.append(entry)
                continue

            if should_exclude(name_lower, exclude_files):
                continue

            ext = entry.suffix.lower()

            if ext not in include_exts and name_lower not in SPECIAL_FILES:
                continue

            try:
                if entry.stat().st_size / 1024 > max_size_kb:
                    continue
            except Exception:
                continue

            if max_files and file_count >= max_files:
                continue

            filtered.append(entry)

        for i, entry in enumerate(filtered):
            last = i == len(filtered) - 1
            connector = "└── " if last else "├── "

            if entry.is_dir():
                tree.append(f"{prefix}{connector}{entry.name}/")
                walk(entry, prefix + ("    " if last else "│   "))

            else:
                try:
                    size = entry.stat().st_size
                except Exception:
                    size = 0

                tree.append(f"{prefix}{connector}{entry.name} ({size} bytes)")

                try:
                    content = entry.read_text(encoding="utf-8", errors="replace")
                except Exception as e:
                    content = f"[READ ERROR: {e}]"

                files.append({
                    "path": entry,
                    "content": content,
                    "size": size
                })

                file_count += 1
                total_size += size

    walk(root)

    return "\n".join(tree), files, file_count, total_size


# =========================
# Output generator
# =========================

def generate_output(tree, files, root):
    out = []

    out += [
        "=" * 70,
        "dir2txt - AI Context Export",
        "=" * 70,
        f"Generated: {datetime.now()}",
        f"Root: {root}",
        "=" * 70,
        ""
    ]

    out.append(tree)

    out += [
        "",
        "=" * 70,
        "FILE CONTENTS",
        "=" * 70,
        ""
    ]

    for i, f in enumerate(files, 1):
        rel = f["path"].name

        out += [
            "=" * 70,
            f"FILE {i}/{len(files)}: {rel}",
            f"SIZE: {f['size']} bytes",
            "=" * 70,
            "",
            f["content"],
            ""
        ]

    return "\n".join(out)


# =========================
# CLI
# =========================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    parser.add_argument("-o", "--output", default="")
    parser.add_argument("--max-size", type=int, default=1024)
    parser.add_argument("--max-files", type=int, default=0)

    args = parser.parse_args()

    root = Path(args.directory).resolve()

    if not root.exists():
        print("Directory not found")
        sys.exit(1)

    include_exts = set(DEFAULT_EXTENSIONS)

    # ✅ FIXED OUTPUT NAME HERE
    output_path = Path(args.output) if args.output else root / f"{root.name}_OneScript.txt"

    tree, files, count, size = build_tree(
        root,
        include_exts,
        DEFAULT_EXCLUDE_DIRS,
        set(),
        args.max_size,
        args.max_files
    )

    print(f"Found {count} files ({size/1024:.1f} KB)")

    output = generate_output(tree, files, root)

    output_path.write_text(output, encoding="utf-8")

    print(f"Saved → {output_path}")


if __name__ == "__main__":
    main()