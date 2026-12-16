"""
bdl_shadow_keyguard.py - refuse to commit if the Ball Don't Lie key leaked into a file.

Checks (1) every staged file, as staged in the git index, and (2) every file under
data/ in the working tree, for the value of BALLDONTLIE_API_KEY (as-is and
URL-encoded). Prints only file paths and counts, never the key or matching text.

Exit 0 = clean, 1 = key found (caller must commit nothing), 2 = no key to check.
When GITHUB_OUTPUT is set, writes staged_hits=<n> and data_hits=<n> to it.
"""
import os
import sys
import subprocess
import urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    if len(key) < 8:
        print("::error::Key guard: BALLDONTLIE_API_KEY is empty or too short to check; refusing to commit.")
        return 2
    needles = {key.encode(), urllib.parse.quote(key, safe="").encode()}
    hit = lambda data: any(n in data for n in needles)

    staged = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"], cwd=BASE,
                            capture_output=True, check=True).stdout.split(b"\0")
    staged_hits = []
    for p in filter(None, staged):
        blob = subprocess.run(["git", "show", b":" + p], cwd=BASE, capture_output=True).stdout
        if hit(blob):
            staged_hits.append(p.decode("utf-8", "replace"))

    data_hits = []
    for root, _, files in os.walk(os.path.join(BASE, "data")):
        for f in files:
            fp = os.path.join(root, f)
            try:
                with open(fp, "rb") as fh:
                    if hit(fh.read()):
                        data_hits.append(os.path.relpath(fp, BASE))
            except OSError:
                pass

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"staged_hits={len(staged_hits)}\ndata_hits={len(data_hits)}\n")
    print(f"Key guard: checked {len([p for p in staged if p])} staged file(s) and data/; "
          f"key found in {len(staged_hits)} staged and {len(data_hits)} data/ file(s).")
    for p in staged_hits:
        print(f"::error::API key found in staged file {p}")
    for p in data_hits:
        print(f"::error::API key found in {p}")
    return 1 if staged_hits or data_hits else 0


if __name__ == "__main__":
    sys.exit(main())
