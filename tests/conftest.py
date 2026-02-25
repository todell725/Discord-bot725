import os
import tempfile

import pytest

# Override settings before any imports that use them
os.environ["DISCORD_TOKEN"] = "test_token"
os.environ["CHROMA_PERSIST_DIR"] = tempfile.mkdtemp()
os.environ["PROFILES_DIR"] = tempfile.mkdtemp()
