"""Interactive local tool for full rebuilds of data/.

Day-to-day updates don't need this: update.py (run every few hours by
.github/workflows/update-data.yml) processes new datamine builds incrementally.
Use this when the extraction logic itself changed and the FM history of every
version has to be regenerated from the datamines in pipeline/input_files/datamines/.
"""
import shutil

from datamine import fetch_build, list_upstream_tags, version_key
from file_prep import find_latest_datamine, has_files_recursive
from paths import DATAMINES_DIR, FM_DIR
from update import Store, extract_fms, update_names_and_images


def ask(question: str) -> bool:
    return input(f"{question}\n(yes/no) ").strip().lower() in ("y", "yes")


def rebuild_fm_history() -> None:
    """Rebuild data/fm/ and the version lists from every local datamine, oldest first."""
    folders = [f for f in DATAMINES_DIR.iterdir()
               if f.is_dir() and f.name.startswith("aces_") and has_files_recursive(f)]
    folders.sort(key=lambda f: version_key(f.name.split("_")[1]))
    if FM_DIR.exists():
        shutil.rmtree(FM_DIR)
    store = Store()
    store.versions, store.oldest_same = [], {}
    for folder in folders:
        version = folder.name.split("_")[1]
        print(f"Processing {version}...", flush=True)
        fms = extract_fms(folder)
        changed = store.add_version(version, fms)
        print(f"  {len(fms)} planes, {changed} changed", flush=True)
    store.save()


def main() -> None:
    if ask("Download the newest datamine build (only the parts the pipeline needs)?"):
        newest = list_upstream_tags()[-1]
        fetch_build(newest, update_names_and_images=True)
        print(f"Downloaded {newest}.")

    latest = find_latest_datamine()
    if not latest:
        raise SystemExit(f"No datamine found in {DATAMINES_DIR}")
    print(f"Newest local datamine: {latest}")

    if ask("Rebuild the FM history of ALL versions from every local datamine? (replaces data/fm/)"):
        rebuild_fm_history()
        print("FM history rebuilt.")

    if ask(f"Regenerate plane names and icons from {latest}?"):
        update_names_and_images(Store(), DATAMINES_DIR / latest)
        print("Names and icons updated.")

    print("This is the end of the script. UUuuuu")


if __name__ == "__main__":
    main()
