"""Use the language implementation with this experiment’s local input paths."""
from pathlib import Path
from runpy import run_path

if __name__ == '__main__':
    run_path(str(Path(__file__).resolve().parents[2] / "08_language/src/agreement.py"), run_name='__main__')
