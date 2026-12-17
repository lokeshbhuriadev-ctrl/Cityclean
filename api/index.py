"""Vercel serverless entrypoint for the CleanCity Flask app."""

import os
import sys

# Ensure project root is importable when Vercel loads api/index.py
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app import app  # noqa: E402, F401
