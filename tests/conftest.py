"""Shared test environment. Never use a real production key in CI."""
import os

os.environ["ANGEL_CREDENTIALS_ENCRYPTION_KEY"] = "YWJjZGVmMDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODk="
