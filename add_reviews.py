"""Adds new event surveys to reviews.json. Usage: python3 add_reviews.py NEW.json [--dry-run]

NEW.json stays OUTSIDE this folder: it holds the original wording. It is a list of
  {"form": "7XZ1z6", "id": "<Tally submission id>", "submittedAt": "<ISO time, UTC>",
   "score": 9, "event": "Business" or null, "repeat": false,
   "answers": {"<question id>": {"original": "...", "public": "..."}}}
or, for a test entry that must not be posted, {"id": "...", "skip": "test"}.
"public" must equal "original" except where a private detail became one of the markers.
Nothing is saved if any check fails.
"""
import datetime as dt, json, pathlib, re, sys
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
PT = ZoneInfo("America/Los_Angeles")
MARKERS = ["[name removed]", "[company removed]", "[contact removed]"]
WRONG, TEN = "What went wrong?", "What would have made it a 10?"
# Only these questions are ever public. Order here is the order shown.
FORMS = {
    "7XZ1z6": {"score": "aAaJrZ", "q": {"jJqzd6": WRONG, "aAqy2y": TEN,
        "7areNz": "What did you or your guests like most?",
        "kJkjRr": "What is one thing we should change for the next event?"}},
    "aOGKgW": {"score": "M67ZJ8", "type": "Reunion", "q": {"VbBNRE": WRONG, "864Wxo": TEN,
        "zG5OYE": "What did you or your classmates like most?",
        "0ZD0JA": "What is one thing we should change for the next reunion?"}},
    "laRK16": {"score": "jJk4B9", "repeat": True, "q": {"Rb6jXP": WRONG, "7areKz": TEN, "2lDd4b": ""}},
    "2jLZWg": {"score": "6WEMWk", "type": "School or student", "q": {"7arMaZ": WRONG, "A4ey4D": TEN,
        "gJ6vJO": "What did you or the students like most?",
        "kJBvJR": "What would have made booking easier?",
        "JevMeo": "What is one thing we should change for the next dance dinner?"}},
}
TYPES = {"Business", "Holiday party", "Birthday or celebration", "School or student"}
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.\w+|https?://|www\.|(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}(?!\d)", re.I)


def same_words(original, public):
    """True when only marked details differ."""
    parts = re.split("(" + "|".join(map(re.escape, MARKERS)) + ")", public)
    rx = "".join(r"[^\n]{1,80}?" if p in MARKERS else re.escape(p) for p in parts)
    return re.fullmatch(rx, original) is not None


def build(r):
    f = FORMS[r["form"]]
    s = r["score"]
    if type(s) is not int or not 0 <= s <= 10:
        raise ValueError(f"{r['id']}: score must be a whole number from 0 to 10")
    if set(r.get("answers", {})) - set(f["q"]):
        raise ValueError(f"{r['id']}: has a question that is not public")
    out = []
    for q, label in f["q"].items():
        a = r.get("answers", {}).get(q)
        if not a or not a["original"].strip():
            continue
        o, p = a["original"].strip(), a["public"].strip()
        if not same_words(o, p):
            raise ValueError(f"{r['id']}: wording changed beyond the markers")
        if CONTACT.search(p):
            raise ValueError(f"{r['id']}: contact details still in the comment")
        out.append((label + "\n" if label else "") + p)
    t = f.get("type") or (r.get("event") if r.get("event") in TYPES else None)
    when = dt.datetime.fromisoformat(r["submittedAt"].replace("Z", "+00:00"))
    if when.tzinfo is None:
        raise ValueError(f"{r['id']}: time needs a zone")
    return [when.astimezone(PT).date().isoformat(), s, "\n\n".join(out), [t] if t else [],
            1 if f.get("repeat") or r.get("repeat") else 0]


def main():
    new = json.loads(pathlib.Path(sys.argv[1]).read_text("utf-8"))
    dry = "--dry-run" in sys.argv
    data = json.loads((HERE / "reviews.json").read_text("utf-8"))
    done = json.loads((HERE / "processed.json").read_text("utf-8"))
    before = [json.dumps(x) for x in data["reviews"]]
    seen, added, skipped = set(done), [], 0
    for r in new:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        done.append(r["id"])
        if "skip" in r:
            skipped += 1
        else:
            added.append(build(r))
    rev = sorted(added + data["reviews"], key=lambda x: x[0], reverse=True)
    after = [json.dumps(x) for x in rev]
    for b in before:
        after.remove(b)  # fails if an existing review changed or went missing
    assert len(after) == len(added)
    today = dt.datetime.now(PT).date().isoformat()
    assert all(x[0] <= today for x in rev), "a review is dated in the future"
    avg = sum(x[1] for x in rev) / len(rev)
    if not dry:
        body = ",\n".join(json.dumps(x, ensure_ascii=False) for x in rev)
        (HERE / "reviews.json").write_text('{"updated":"%s","reviews":[\n%s\n]}\n' % (today, body), "utf-8")
        (HERE / "processed.json").write_text(json.dumps(done, indent=0) + "\n", "utf-8")
    print(f"{'DRY RUN. ' if dry else ''}Added {len(added)}, skipped {skipped} test, total {len(rev)} scores, "
          f"{sum(bool(x[2]) for x in rev)} comments, average {avg:.2f} (page shows {avg:.1f}), updated {today}")


if __name__ == "__main__":
    main()
