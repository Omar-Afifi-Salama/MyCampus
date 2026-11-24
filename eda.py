#!/usr/bin/env python3
"""eda.py — thin shim; the EDA lives in the eda/ package (eda.__main__).

Run either `python3 eda.py` (kept for older docs) or `python3 -m eda`.
"""

from eda.__main__ import main

if __name__ == "__main__":
    main()
