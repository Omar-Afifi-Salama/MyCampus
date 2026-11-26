"""All thresholds in one place."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "cleaned"
CURRENT_WEEK = 8          # current term is frozen at week 8
RISK_PCT = 60             # standing below this = at risk
ABS_WARN, ABS_RED = 20, 25  # absence % thresholds
SLEEP_BAND = (7, 9)       # healthy sleep, hours
PROGRAM_YEARS = 4         # standard degree length; failing >3 courses = +1 semester, >6 = +1 year
TOTAL_CREDITS = 480       # credits needed to graduate (4 years x 120)
ACTIVE_TARGET = 30        # recommended active (movement) minutes per day
FAIL_WATCH_PCT = 15       # module fail rate above this = college module watch
GAP_WATCH_PP = 5          # IMD pass-any gap (pp) above this = college equity watch
N_SMALL = 30              # groups smaller than this are suppressed on screens
