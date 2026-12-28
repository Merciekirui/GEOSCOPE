"""Score the eight regime-study days with the same title filter as the daily news study."""
from pathlib import Path
from runpy import run_path

if __name__ == '__main__':
    run_path(str(Path(__file__).resolve().parents[2] / "08_language/acquire/score.py"), run_name='__main__')
