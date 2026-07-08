import sys
from pathlib import Path

# Rend `src` importable comme depuis backend/main.py
sys.path.insert(0, str(Path(__file__).parent.parent))
