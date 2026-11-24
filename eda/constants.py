"""eda.constants — the frozen contract constants shared by all EDA sections."""

TRAIN_TERMS = ("2024A", "2024B", "2025A")
VAL_TERM = "2025B"
C5_FEATURES = ("attendance_pct", "mean_daily_clicks", "regularity",
               "score_so_far", "graded_ratio")  # fixed order = the contract
