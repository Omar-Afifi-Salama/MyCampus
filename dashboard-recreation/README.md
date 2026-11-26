# AMS 1910 Student Dashboard (stage 1)
1. Put the cleaned CSVs in `data/cleaned/`, `edin_logo.png` in `assets/`, nature photos in `assets/nature/`.
2. `pip install -r requirements.txt`
3. `python -m unittest tests/test_grades.py`
4. `python -m backend.app` then open http://localhost:5000

Assumptions: today = week 8 of the current term. "Due within 7 days" = week_due is this week or next; 14 days = up to two weeks ahead. "Missing" = no submission row (blank scores with a row are MNAR, not missing). No grade points exist in the data, so GPA shows `prior_gpa` only. Thresholds live in `backend/config.py`.
