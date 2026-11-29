"""Regression for the replacement of the retired browser-only lab dialogue."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name('build_opening.py')),run_name='__main__')
