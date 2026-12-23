"""hand_checks.py - what was read and decided by hand, kept apart from what is computed."""

# (data.bin name or BDL id, BDL id or NBA id) pairs that must never be joined.
EXCLUDE_PAIRS = set()

# normalized name -> result of reading the career spans, teams and ids of everyone who shares it
SAME_NAME = {}

SUMMARY = ""
REVIEW = ""
