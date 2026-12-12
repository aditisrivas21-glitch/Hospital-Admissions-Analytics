"""One command: regenerate data, run pipeline, tests, notebook and deck.  python run_all.py"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent
sys.path.insert(0, str(R / "src"))
from hospital_analytics import pipeline

pipeline.run(regenerate=True)
for cmd in ([sys.executable, "-m", "pytest", "tests", "-q"], [sys.executable, "notebooks/build_notebook.py"],
            [sys.executable, "presentation/build_deck.py"]):
    subprocess.run(cmd, cwd=R, check=True)
print("All steps completed.")
