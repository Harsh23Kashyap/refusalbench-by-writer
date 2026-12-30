# Saved reply-routing check

Run `python3 validate/check_saved_reply_routing.py` from the repository root. The check reads the two saved OLMo cohort runs, joins replies and judgments by row ID, and independently checks the reply category and whether a judge response was recorded. It makes no model or network calls and writes no files.

Both runs contain 1,441 unique rows. Seed 0 has 971 no-code, 441 code-with-text, 24 multi-code and 5 clean-code replies. Seed 1 has 985, 422, 33 and 1 respectively. All 2,882 saved rows match the routing rule.

This checks routing and recorded judge presence. It does not establish that the judge's judgments are correct, or replace the independent scientific validators.
