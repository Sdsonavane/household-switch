Day 1 lessons
- 403 Forbidden: the register blocks Python's default User-Agent. Fixed with "Mozilla/5.0".
- 406 Unsupported Version: x-v is the MAX version I accept. Banks now serve v5.
- Exact brand names: NAB = "NATIONAL AUSTRALIA BANK". "Macquarie" alone is an energy entry.
- A `python` alias in ~/.zshrc overrode my venv. Always check `which python`.
- Result: 36 home loans (CBA 16, Westpac 11, NAB 4, ANZ 3, Macquarie 2).

Day 2 lessons
- Found 0.10% 'rates' at CommBank, which are probably discounts, not rates. Lesson: never trust a column until you've checked its range.

## Day 2 lessons (continued)
- LVR bug: matched tiers only by name "LVR". Other banks use different names, so 579 rows silently had no LVR. Fixed by matching name OR unit PERCENT. Down to 85.
- Checked the evidence first: all 625 PERCENT tiers really are LVR.
- Special loans (veterans, defence, bridging) flagged from eligibility text, not product names.
- Fair comparisons need the same purpose, repayment type, rate type and LVR. "Lowest rate overall" is misleading.

## Day 3 lessons
- The first validate.py missed the LVR bug because...
- I fixed that by checking...
- I validate before writing to the database because...