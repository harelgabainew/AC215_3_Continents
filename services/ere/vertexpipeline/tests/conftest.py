import sys
from pathlib import Path

# Import ere_pipeline_steps from services/ere/vertexpipeline without installing it.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
