"""Repository paths shared by all pipeline scripts.

Everything is resolved from this file's location, so scripts work no matter
which directory they are started from.
"""
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parent

# Generated data, committed to git and served by the website.
DATA_DIR = REPO_ROOT / "data"
FM_DIR = DATA_DIR / "fm"                # fm_<version>/<plane>.json, written only when a plane's FM changed
NAMES_DIR = DATA_DIR / "names"          # plane name lists, version lists
IMAGES_DIR = DATA_DIR / "images"        # plane icons from the datamine atlas
META_PATH = DATA_DIR / "meta.json"      # which datamine build the data was made from

# Downloaded datamine files. Large, gitignored, safe to delete.
INPUT_DIR = PIPELINE_DIR / "input_files"
DATAMINES_DIR = INPUT_DIR / "datamines"         # aces_<version>/gamedata/...
VEHICLE_NAMES_DIR = INPUT_DIR / "vehicle_names"  # units.csv of the newest datamine
VEHICLE_IMAGES_DIR = INPUT_DIR / "vehicle_images"  # plane icons of the newest datamine
