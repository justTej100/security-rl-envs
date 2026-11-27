"""Prompt-injection environment for agents that search documents."""
import sys
from pathlib import Path

# Lets run.py, watch.py and the tests import shared/ from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
