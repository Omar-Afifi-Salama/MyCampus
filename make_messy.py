#!/usr/bin/env python3
"""Thin launcher for the IMPERFECTION LAYER -- all logic lives in messy/."""
import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from messy.cli import main

raise SystemExit(main())
