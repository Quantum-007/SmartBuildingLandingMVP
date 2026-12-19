#!/usr/bin/env python3
"""Standalone CLI demo for the Maryland feeder digital twin."""

from feeder_twin.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["demo", "--season", "summer_heatwave", "--hours", "24"]))
