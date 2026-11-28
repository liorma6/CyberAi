"""WSGI entry point, placed under api/ by prepare_vercel.py."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cloud.runtime import app
