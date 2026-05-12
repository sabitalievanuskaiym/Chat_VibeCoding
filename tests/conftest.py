"""Pytest configuration: isolated SQLite file before importing the app."""

import os
import tempfile

_fd, _TEST_DB = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
