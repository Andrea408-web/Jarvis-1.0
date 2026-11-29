"""Legacy test entry: the phone-shaped menu has been replaced by direct entries."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name('trimmed_shell.py')),run_name='__main__')
