#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thin wrapper for the MyCampus CLEAN data generator (see gen/ package)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gen.cli import main
raise SystemExit(main())
