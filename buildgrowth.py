"""Show which paths gained or lost file contents while a command ran."""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys


def snapshot(root):
    """Aggregate regular-file lengths by top-level path without following links."""
    free = shutil.disk_usage(root).free
    totals = {}
    skipped = 0
    device = os.stat(root).st_dev
    pending = [(root, None)]
    while pending:
        directory, group = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except OSError:
                        skipped += 1
                        continue
                    if info.st_dev != device:
                        continue
                    key = entry.name if group is None else group
                    if stat.S_ISDIR(info.st_mode):
                        pending.append((entry.path, key))
                    elif stat.S_ISREG(info.st_mode):
                        totals[key] = totals.get(key, 0) + info.st_size
        except OSError:
            if group is None:
                raise
            skipped += 1
    return totals, skipped, free


def changes(before, after):
    rows = []
    for path in before.keys() | after.keys():
        delta = after.get(path, 0) - before.get(path, 0)
        if delta:
            rows.append({"path": path, "change_bytes": delta})
    return sorted(rows, key=lambda row: (-abs(row["change_bytes"]), row["path"]))


def amount(value):
    magnitude = abs(value)
    unit = "B"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if magnitude < 1024 or unit == "PiB":
            break
        magnitude /= 1024
    return f"{'+' if value >= 0 else '-'}{magnitude:g} {unit}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="tree to measure (default: current directory)")
    parser.add_argument("--json", action="store_true", help="write the report as JSON to stderr")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- COMMAND [ARG ...]")
    args = parser.parse_args()
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not cmd:
        parser.error("supply a command after --")
    root = os.path.abspath(args.root)
    try:
        before, skipped_before, free_before = snapshot(root)
    except OSError as error:
        parser.exit(2, f"buildgrowth: cannot measure root: {error}\n")
    try:
        result = subprocess.run(cmd)
        code = result.returncode if result.returncode >= 0 else 128 - result.returncode
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        code = 127
    except OSError as error:
        print(error, file=sys.stderr)
        code = 126
    try:
        after, skipped_after, free_after = snapshot(root)
    except OSError as error:
        print(f"buildgrowth: final scan failed: {error}", file=sys.stderr)
        return code or 2
    rows = changes(before, after)
    total = sum(row["change_bytes"] for row in rows)
    free_delta = free_after - free_before
    if args.json:
        print(json.dumps({"root": root, "exit_code": code, "file_bytes_change": total,
                          "volume_free_bytes_change": free_delta, "paths": rows,
                          "skipped_before": skipped_before, "skipped_after": skipped_after}),
              file=sys.stderr)
    else:
        print(f"File size change: {amount(total)} | Volume free change: {amount(free_delta)}"
              f" | Command exit: {code}", file=sys.stderr)
        for row in rows[:10]:
            print(f"{amount(row['change_bytes']):>13}  {ascii(row['path'])}", file=sys.stderr)
        if skipped_before or skipped_after:
            print(f"Incomplete scan: skipped {skipped_before} entries before and "
                  f"{skipped_after} after.", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
