"""Incremental data update: bring data/ up to date with the newest datamine.

    uv run --project pipeline pipeline/update.py            # fetch + process new builds
    uv run --project pipeline pipeline/update.py --check    # only report what would change

Version policy (matches how versions were curated by hand before):
  * one entry per major update, using its newest build; a newer build of the
    same major update replaces the older one (2.61.0.64 -> 2.61.0.65);
  * dev-server majors (even minor, e.g. 2.62) are kept only until the release
    that follows them exists; then they are dropped;
  * older majors are never re-processed; a hotfix to the current release while
    a dev entry exists replaces the release entry and then re-adds the dev one.

For each processed build, a plane's FM file is written to data/fm/fm_<version>/
only if it differs from that plane's newest stored FM, and
oldest_same_fm_dict.json records which versions have a file for that plane.
This gives the same result as rebuilding every version from scratch with
batch_runner.py, without needing every old datamine on disk.
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from blkx_parsers import central_parser, fm_parser
from datamine import (fetch_build, group_of, is_dev, list_upstream_tags,
                      newest_build_per_group, version_key)
from file_prep import clean_fm_for_comparison, fileprepper
from paths import FM_DIR, IMAGES_DIR, META_PATH, NAMES_DIR, VEHICLE_IMAGES_DIR, VEHICLE_NAMES_DIR
from plane_mass_calculator import ammo_mass_calculator, gun_ammocount_assembler
from plane_names_inator import (central_fm_jsoner, central_to_fm_giver, ingame_central_names_lister,
                                planeinfoarray_maker, valid_plane_checker, vehicle_image_name_jsoner)

VERSIONS_PATH = NAMES_DIR / "all_versions_list.json"
OLDEST_SAME_PATH = NAMES_DIR / "oldest_same_fm_dict.json"


def log(msg: str) -> None:
    print(msg, flush=True)


def warn(msg: str) -> None:
    prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "WARNING: "
    print(prefix + msg, flush=True)


def normalized(obj):
    """What `obj` looks like after a JSON round trip (tuples -> lists, etc.)."""
    return json.loads(json.dumps(obj))


def extract_fms(aces_dir: Path) -> dict[str, dict]:
    """Website FM dict for every valid plane in one datamine build.

    Same steps as step 4 of batch_runner.py.
    """
    central_dir = str(aces_dir / "gamedata" / "flightmodels") + "/"
    fm_dir = central_dir + "fm/"
    gun_dir = str(aces_dir / "gamedata" / "weapons") + "/"
    fms: dict[str, dict] = {}
    failed: list[str] = []
    for central_path in sorted(Path(central_dir).iterdir()):
        if not central_path.is_file() or central_path.suffix != ".blkx":
            continue
        central_name = central_path.name[:-5]
        try:
            fm_file = central_to_fm_giver(central_name, central_dir, ".blkx")
            if not fm_file or not os.path.isfile(os.path.join(fm_dir, fm_file)):
                continue
            central_dict = central_parser(central_dir, central_name, ".blkx")
            fm_dict = fm_parser(fm_dir, fm_file[:-5], ".blkx")
            if not valid_plane_checker(central_name, central_dict, fm_dict):
                continue
            gunammo = gun_ammocount_assembler(central_dict, str(aces_dir))
            gun_ammo_mass = ammo_mass_calculator(gun_dir, gunammo)
            fm_dict = fileprepper(central_dict, fm_dict, gun_ammo_mass)
            fms[central_name] = normalized(clean_fm_for_comparison(fm_dict.copy()))
        except Exception as exc:  # one broken plane must not block every other update
            failed.append(central_name)
            warn(f"{aces_dir.name}: skipped {central_name}: {type(exc).__name__}: {exc}")
    if failed:
        warn(f"{aces_dir.name}: {len(failed)} planes failed: {', '.join(failed)}")
    return fms


class Store:
    """The FM history in data/: version list + per-plane changed-version lists."""

    def __init__(self) -> None:
        self.versions: list[str] = json.loads(VERSIONS_PATH.read_text())
        self.oldest_same: dict[str, list[str]] = json.loads(OLDEST_SAME_PATH.read_text())

    def newest(self) -> str:
        return max(self.versions, key=version_key)

    def latest_fm(self, plane: str):
        versions = self.oldest_same.get(plane)
        if not versions:
            return None
        path = FM_DIR / f"fm_{versions[0]}" / f"{plane}.json"
        return json.loads(path.read_text())

    def remove_version(self, version: str) -> None:
        log(f"Removing version {version}")
        shutil.rmtree(FM_DIR / f"fm_{version}", ignore_errors=True)
        self.versions.remove(version)
        for plane in list(self.oldest_same):
            versions = [v for v in self.oldest_same[plane] if v != version]
            if versions:
                self.oldest_same[plane] = versions
            else:
                del self.oldest_same[plane]

    def add_version(self, version: str, fms: dict[str, dict]) -> int:
        if self.versions and version_key(version) <= version_key(self.newest()):
            raise ValueError(f"{version} is not newer than stored {self.newest()}")
        out_dir = FM_DIR / f"fm_{version}"
        changed = 0
        for plane in sorted(fms):
            if self.latest_fm(plane) == fms[plane]:
                continue
            out_dir.mkdir(parents=True, exist_ok=True)
            with open(out_dir / f"{plane}.json", "w") as f:
                json.dump(fms[plane], f, indent=1)
            self.oldest_same.setdefault(plane, []).insert(0, version)
            changed += 1
        self.versions.append(version)
        self.versions.sort(key=version_key, reverse=True)
        return changed

    def save(self) -> None:
        VERSIONS_PATH.write_text(json.dumps(self.versions, indent=1))
        OLDEST_SAME_PATH.write_text(json.dumps(self.oldest_same, indent=1))


def wanted_builds(store: Store, upstream_tags: list[str]) -> tuple[dict, dict]:
    """(wanted, stored): build per major update, from the newest stored release up."""
    releases = [v for v in store.versions if not is_dev(v)] or store.versions
    floor = group_of(max(releases, key=version_key))
    per_group = newest_build_per_group(upstream_tags)
    release_groups = [g for g in per_group if g[1] % 2 == 1]
    wanted = {}
    for group, tag in per_group.items():
        if group < floor:
            continue  # older major updates are never re-processed
        if is_dev(tag) and any(g > group for g in release_groups):
            continue  # dev build already superseded by its release
        wanted[group] = tag
    stored = {group_of(v): v for v in store.versions if group_of(v) >= floor}
    for group, version in stored.items():  # never replace with an older build
        if group in wanted and version_key(wanted[group]) < version_key(version):
            wanted[group] = version
    return wanted, stored


def plan_targets(store: Store, upstream_tags: list[str]) -> list[str]:
    """Builds to process, oldest first.

    Everything from the oldest out-of-date major update upward is reprocessed,
    because each version's FM files are stored as changes against the one
    before it. E.g. a 2.61 hotfix while 2.62 dev is stored means: replace 2.61,
    then re-add 2.62 on top of it.
    """
    wanted, stored = wanted_builds(store, upstream_tags)
    out_of_date = [g for g in set(wanted) | set(stored) if wanted.get(g) != stored.get(g)]
    if not out_of_date:
        return []
    first = min(out_of_date)
    return [wanted[g] for g in sorted(wanted) if g >= first]


def make_room_for(store: Store, tag: str) -> None:
    """Drop stored entries that `tag` replaces or supersedes."""
    for version in list(store.versions):
        same_or_newer = group_of(version) >= group_of(tag)
        stale_dev = not is_dev(tag) and is_dev(version) and version_key(version) < version_key(tag)
        if same_or_newer or stale_dev:
            store.remove_version(version)


def update_names_and_images(store: Store, aces_dir: Path) -> None:
    """Regenerate plane name lists and icons from the newest build."""
    central_dir = str(aces_dir / "gamedata" / "flightmodels") + "/"
    fm_dir = central_dir + "fm/"
    names_dir = str(NAMES_DIR) + "/"
    central_fm_jsoner(central_dir, fm_dir, names_dir, ".blkx")
    ingame_central_names_lister(str(VEHICLE_NAMES_DIR) + "/", names_dir, fm_dir)
    vehicle_image_name_jsoner(str(VEHICLE_IMAGES_DIR) + "/", names_dir,
                              str(NAMES_DIR / "central-fm_plane_names.json"))
    planeinfoarray_maker(names_dir)

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    wanted = {f"{plane}.png" for plane in store.oldest_same
              if (VEHICLE_IMAGES_DIR / f"{plane}.png").is_file()}
    for stale in set(p.name for p in IMAGES_DIR.glob("*.png")) - wanted:
        (IMAGES_DIR / stale).unlink()
    for name in wanted:
        src, dst = VEHICLE_IMAGES_DIR / name, IMAGES_DIR / name
        if not dst.exists() or src.read_bytes() != dst.read_bytes():
            shutil.copy2(src, dst)


def write_github_output(**values: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as f:
            for key, value in values.items():
                f.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="only report what would be processed")
    parser.add_argument("--tags", nargs="*", help="process these builds instead of asking upstream")
    args = parser.parse_args()

    store = Store()
    tags = args.tags if args.tags else list_upstream_tags()
    targets = plan_targets(store, tags)
    log(f"Stored newest: {store.newest()}; upstream newest: {max(tags, key=version_key)}")
    log(f"To process: {', '.join(targets) or 'nothing, data is up to date'}")
    write_github_output(has_updates=str(bool(targets)).lower(), targets=" ".join(targets))
    if args.check or not targets:
        return 0

    for i, tag in enumerate(targets):
        last = i == len(targets) - 1
        aces_dir = fetch_build(tag, update_names_and_images=last)
        log(f"Extracting flight models from {tag}...")
        fms = extract_fms(aces_dir)
        if len(fms) < 500:
            raise RuntimeError(f"Only {len(fms)} planes found in {tag}; refusing to continue")
        make_room_for(store, tag)
        changed = store.add_version(tag, fms)
        log(f"{tag}: {len(fms)} planes, {changed} with changed flight models")
        store.save()
        if last:
            log("Updating plane names and icons...")
            update_names_and_images(store, aces_dir)

    META_PATH.write_text(json.dumps({
        "latest_version": store.newest(),
        "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }, indent=1) + "\n")
    log("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
