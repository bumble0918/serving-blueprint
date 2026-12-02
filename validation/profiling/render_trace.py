#!/usr/bin/env python3
"""Render a serving trace using the versioned validation script."""

import runpy
from pathlib import Path


if __name__ == "__main__":
    script = Path(__file__).parents[1] / "scripts" / "render_serving_strace.py"
    runpy.run_path(str(script), run_name="__main__")
