"""Target entry keeps existing migration worker suppression unchanged."""
import os
from pathlib import Path
from app.main import app as core
from ml_compat_policy import TargetGate

# Leave disabled while preparing. Restore the existing upload worker only after
# final data handoff and confirmation that the old worker is stopped.
if os.getenv("ML_MIGRATION_START_WORKER") != "1":
    core.router.on_startup = [f for f in core.router.on_startup
                              if f.__name__ != "start_worker"]
ready_file = Path(os.environ.get("ML_MIGRATION_READY_FILE", "/data/ml-cutover.ready"))
app = TargetGate(core, os.environ["SERVICE_AUTH_TOKEN"], ready_file.is_file)
