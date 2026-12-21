"""Shared test environment. Never use a real production key in CI."""
import os

os.environ.setdefault("SHAREMARKET_ACCESS_KEY", "test-only-sharemarket-access-key-32chars")
