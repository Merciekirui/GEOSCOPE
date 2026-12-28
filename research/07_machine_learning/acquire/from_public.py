"""Use the econometrics implementation with this experiment’s local input paths."""
from pathlib import Path
from runpy import run_path

if __name__ == '__main__':
    run_path(str(Path(__file__).resolve().parents[2] / "06_econometrics/acquire/from_public.py"), run_name='__main__')
