"""Central configuration. Values can be overridden via environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = Path(os.getenv("REVINSIGHT_DB", DATA_DIR / "revinsight.db"))
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

# Anomaly detection
ZSCORE_THRESHOLD = float(os.getenv("REVINSIGHT_ZSCORE", "3.0"))
ISO_CONTAMINATION = float(os.getenv("REVINSIGHT_CONTAMINATION", "0.04"))

# Verifier
NUMERIC_TOLERANCE = 0.01          # relative tolerance when checking a claim against source
MAX_REVISIONS = int(os.getenv("REVINSIGHT_MAX_REVISIONS", "2"))

# LLM. If a key is present the real provider is used; otherwise the deterministic
# offline writer runs, so the whole pipeline works with zero external dependencies.
LLM_PROVIDER = os.getenv("REVINSIGHT_LLM_PROVIDER", "auto")  # auto | openai | anthropic | mock
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
LLM_MODEL = os.getenv("REVINSIGHT_LLM_MODEL", "")
