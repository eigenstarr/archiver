#!/usr/bin/env python3
"""Score answer files against the key. Usage: python3 score.py key.json answers/*.json"""
import json, pathlib, re, sys

def has(token, text):
    """Whole-token match, so 685 does not match 1685 and 27 does not match 2027."""
    return re.search(rf"(?<![\w]){re.escape(token.lower())}(?![\w])", text.lower()) is not None


def right(k, a):
    if any(has(t, a) for t in k.get("reject", [])):
        return False
    if k.get("accept_all"):
        return all(has(t, a) for t in k["accept_all"])
    a2 = re.sub(r"(?<=\d)[ ,.](?=\d{3}(?!\d))", "", a)  # 20,125 -> 20125
    return any(has(t, a) or has(t, a2) for t in k.get("accept", [])) and all(has(t, a) for t in k.get("also", []))


if __name__ == "__main__":
    key = json.load(open(sys.argv[1]))
    for f in sys.argv[2:]:
        ans = json.load(open(f))
        wrong = {q: ans.get(q, "(missing)") for q in key if not right(key[q], str(ans.get(q, "")))}
        print(f"{pathlib.Path(f).stem}: {len(key) - len(wrong)}/{len(key)}", wrong or "")
