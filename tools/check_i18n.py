#!/usr/bin/env python3
"""Checks site translations against tools/i18n/en.json: same keys and list lengths, the same
{placeholders}, no empty strings. Usage: python3 tools/check_i18n.py [lang ...]"""
import json, pathlib, re, sys

I18N = pathlib.Path(__file__).resolve().parent / "i18n"
EN = json.loads((I18N / "en.json").read_text())
PLACEHOLDER = re.compile(r"\{\w+\}")


def walk(ref, val, path, problems):
    if isinstance(ref, dict):
        if not isinstance(val, dict) or set(ref) != set(val):
            problems.append(f"{path}: keys differ: {sorted(set(ref) ^ set(val if isinstance(val, dict) else {}))}")
            return
        for k in ref:
            walk(ref[k], val[k], f"{path}.{k}", problems)
    elif isinstance(ref, list):
        if not isinstance(val, list) or len(ref) != len(val):
            problems.append(f"{path}: expected a list of {len(ref)}")
            return
        for i, (r, v) in enumerate(zip(ref, val)):
            walk(r, v, f"{path}[{i}]", problems)
    else:
        if not isinstance(val, str) or not val.strip():
            problems.append(f"{path}: empty")
        else:
            expected = sorted(re.findall(PLACEHOLDER, ref))
            if expected != sorted(re.findall(PLACEHOLDER, val)):
                problems.append(f"{path}: placeholders {expected} missing or changed")


ok = True
for lang in sys.argv[1:] or sorted(p.stem for p in I18N.glob("*.json") if p.stem != "en"):
    problems = []
    walk(EN, json.loads((I18N / f"{lang}.json").read_text()), lang, problems)
    print(f"{lang}: {'OK' if not problems else str(len(problems)) + ' problem(s)'}")
    for p in problems:
        print("  -", p)
    ok = ok and not problems
sys.exit(0 if ok else 1)
