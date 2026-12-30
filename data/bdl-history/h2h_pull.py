"""
h2h_pull.py - fetch.py's pull again, plus-minus included, for Head to Head. By hand only.

Same rules as fetch.py (190 calls a minute, 08:00-23:50 Madrid, resumes, key never printed).
Raw answers go to data/bdl-history/raw-h2h/ (gitignored, Actions cache only, never committed).
Exit: 0 done, 3 paused (run again to continue), 1 failed.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch  # noqa: E402

fetch.RAW = os.path.join(HERE, "raw-h2h")
fetch.STATE = os.path.join(fetch.RAW, "state.json")
fetch.STATS = fetch.STATS + ("plus_minus",)

if __name__ == "__main__":
    sys.argv = sys.argv[:1]
    sys.exit(fetch.main())
