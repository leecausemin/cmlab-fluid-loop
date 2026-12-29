"""Check that the guides from the team are still complete and unchanged.

  guide:start ... guide:end          the workflow lead's guide, compared with
                                     docs/original-guide/
  cfd-owner:start ... cfd-owner:end  the CFD owner's guide, compared with the
                                     original/ folder of the project it was for
Only link targets may differ. Run: python scripts/check_guide.py [project folder]
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = ROOT / "docs" / "original-guide"


def sentences(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)  # Link targets may change.
    parts = []
    for line in text.splitlines():
        line = line.strip()
        heading = line.startswith("#")
        parts += [line] if heading else re.split(r"(?<=[.?!]) (?=[A-Z가-힣*\[`])", line)
    return Counter(part for part in parts if part and part != "---")


def check(mark, paths, extra=()):
    """Compare the original files with the text between one pair of marks."""
    original = Counter()
    for path in paths:
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\A---\nname: .*\ndescription: ", "", text)
        original += sentences(text)
    pattern = re.compile(rf"<!-- {mark}:start -->\n(.*?)<!-- {mark}:end -->", re.S)
    used = Counter()
    files = [path for folder in ("skills", "references") for path in (ROOT / folder).rglob("*.md")]
    for path in [*files, *extra]:
        for block in pattern.findall(path.read_text(encoding="utf-8")):
            used += sentences(block)
    missing = [part for part in original if used[part] < original[part]]
    changed = [part for part in used if part not in original]
    repeated = [
        part for part in used
        if used[part] > original[part] > 0 and not part.startswith("#")
    ]
    for title, parts in (("Missing", missing), ("Not in the original", changed), ("Repeated", repeated)):
        for part in parts:
            print(f"{title}: {part}")
    print(f"{mark}: {sum(original.values())} original sentences, {len(missing)} missing, "
          f"{len(changed)} changed, {len(repeated)} repeated.")
    return bool(not original or missing or changed or repeated)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    results = [check("guide", sorted(ORIGINALS.glob("*.md")))]
    if len(sys.argv) > 1:
        project = Path(sys.argv[1])
        originals = sorted((project / "original").glob("*.md"))
        results.append(check("cfd-owner", originals, [project / "CFD_GUIDE.md"]))
    return any(results)


if __name__ == "__main__":
    sys.exit(main())
