#!/usr/bin/env python3
"""json-flatten —— 把嵌套 JSON / JSONL 压平成 CSV 表，数组下标变成列名。

  python json_flatten.py api.json -o api.csv
  python json_flatten.py events.jsonl --tsv > events.tsv
  cat data.json | python json_flatten.py

零依赖，只用标准库。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys


def fix_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def flatten(value, prefix: str, separator: str, out: dict[str, object]) -> None:
    if isinstance(value, dict):
        if not value and prefix:
            out[prefix] = ""
            return
        for key, child in value.items():
            name = f"{prefix}{separator}{key}" if prefix else str(key)
            flatten(child, name, separator, out)
    elif isinstance(value, list):
        if not value and prefix:
            out[prefix] = ""
            return
        for index, child in enumerate(value):
            flatten(child, f"{prefix}[{index}]", separator, out)
    else:
        out[prefix] = "" if value is None else value


def load_records(text: str, jsonl: bool) -> list[object]:
    text = text.strip()
    if not text:
        return []
    if jsonl:
        records: list[object] = []
        for number, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise SystemExit(f"第 {number} 行不是合法 JSON：{error}")
        return records

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise SystemExit(f"JSON 解析失败：{error}")
    if isinstance(data, list):
        return data
    return [data]


def cell(value: object) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def main() -> int:
    fix_stdout()
    parser = argparse.ArgumentParser(description="嵌套 JSON / JSONL → 扁平 CSV")
    parser.add_argument("path", nargs="?", help="输入文件；省略则读 stdin")
    parser.add_argument("-o", "--output", metavar="FILE", help="输出文件；省略则打到 stdout")
    parser.add_argument("--tsv", action="store_true", help="用 Tab 分隔")
    parser.add_argument("--jsonl", action="store_true", help="按 JSON Lines 解析（每行一个对象）")
    parser.add_argument("--sep", default=".", help="键的分隔符，默认 .")
    parser.add_argument("--no-header", action="store_true", help="不输出表头")
    args = parser.parse_args()

    if args.path:
        with open(args.path, encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
        jsonl = args.jsonl or args.path.lower().endswith((".jsonl", ".ndjson"))
    else:
        text = sys.stdin.read()
        jsonl = args.jsonl

    records = load_records(text, jsonl)
    if not records:
        print("没有可转换的记录。", file=sys.stderr)
        return 0

    rows: list[dict[str, str]] = []
    columns: list[str] = []
    seen: set[str] = set()
    for record in records:
        flat: dict[str, object] = {}
        flatten(record, "", args.sep, flat)
        if not flat and not isinstance(record, dict):
            flat[str(record)] = record
        row = {key: cell(value) for key, value in flat.items()}
        rows.append(row)
        for key in row:
            if key not in seen:
                seen.add(key)
                columns.append(key)

    delimiter = "\t" if args.tsv else ","
    target = open(args.output, "w", newline="", encoding="utf-8-sig") if args.output else sys.stdout
    try:
        writer = csv.DictWriter(target, fieldnames=columns, delimiter=delimiter,
                                restval="", extrasaction="ignore", quoting=csv.QUOTE_MINIMAL)
        if not args.no_header:
            writer.writeheader()
        writer.writerows(rows)
    finally:
        if args.output:
            target.close()

    print(f"已转换 {len(rows)} 行 × {len(columns)} 列" + (f" → {args.output}" if args.output else ""),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
