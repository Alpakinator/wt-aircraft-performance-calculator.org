"""Finding and downloading War Thunder datamine builds.

Upstream (gszabi99/War-Thunder-Datamine) tags every game build, e.g. "2.61.0.65".
Only a small part of each build is needed, so builds are fetched with a
shallow, blobless, sparse git checkout: a few hundred MB instead of the
whole multi-GB repository.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from paths import DATAMINES_DIR, INPUT_DIR, VEHICLE_IMAGES_DIR, VEHICLE_NAMES_DIR

UPSTREAM_URL = "https://github.com/gszabi99/War-Thunder-Datamine.git"

SPARSE_PATTERNS = [
    "/version",
    "/aces.vromfs.bin_u/gamedata/flightmodels/*.blkx",
    "/aces.vromfs.bin_u/gamedata/flightmodels/fm/",
    "/aces.vromfs.bin_u/gamedata/flightmodels/weaponpresets/",
    "/aces.vromfs.bin_u/gamedata/weapons/*.blkx",
    "/aces.vromfs.bin_u/gamedata/weapons/rocketguns/",
    "/lang.vromfs.bin_u/lang/units.csv",
    "/atlases.vromfs.bin_u/units/",
]


def version_key(version: str) -> tuple[int, ...]:
    """Sortable key for "2.61.0.65"-style versions. "1.89" sorts as (1, 89, 0, 0)."""
    parts = [int(p) for p in version.split(".")]
    return tuple(parts + [0] * (4 - len(parts)))


def group_of(version: str) -> tuple[int, int]:
    """Major update a build belongs to, e.g. "2.61.0.65" -> (2, 61)."""
    major, minor = version_key(version)[:2]
    return major, minor


def is_dev(version: str) -> bool:
    """Even minor versions are dev-server builds (2.56 dev becomes 2.57 live)."""
    return group_of(version)[1] % 2 == 0


def list_upstream_tags() -> list[str]:
    out = subprocess.run(
        ["git", "ls-remote", "--tags", "--refs", UPSTREAM_URL],
        check=True, capture_output=True, text=True,
    ).stdout
    tags = []
    for line in out.splitlines():
        tag = line.split("refs/tags/", 1)[-1].strip()
        if tag and all(p.isdigit() for p in tag.split(".")):
            tags.append(tag)
    return sorted(tags, key=version_key)


def newest_build_per_group(tags: list[str]) -> dict[tuple[int, int], str]:
    newest: dict[tuple[int, int], str] = {}
    for tag in sorted(tags, key=version_key):
        newest[group_of(tag)] = tag
    return newest


def _git(args: list[str], cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True)


def fetch_build(tag: str, update_names_and_images: bool) -> Path:
    """Download the parts of datamine build `tag` the pipeline needs.

    Returns the aces directory (containing gamedata/). Already downloaded
    builds are reused. When `update_names_and_images` is set, units.csv and the
    plane icons of this build replace the ones in input_files/.
    """
    aces_dir = DATAMINES_DIR / f"aces_{tag}"
    have_aces = (aces_dir / "gamedata" / "flightmodels" / "fm").is_dir()
    if have_aces and not update_names_and_images:
        return aces_dir

    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="datamine_", dir=INPUT_DIR) as tmp:
        repo = Path(tmp)
        print(f"Fetching datamine {tag} (sparse)...", flush=True)
        _git(["init", "-q"], repo)
        _git(["remote", "add", "origin", UPSTREAM_URL], repo)
        _git(["sparse-checkout", "set", "--no-cone", *SPARSE_PATTERNS], repo)
        _git(["-c", "http.version=HTTP/1.1", "fetch", "-q", "--depth", "1",
              "--filter=blob:none", "origin", f"refs/tags/{tag}"], repo)
        _git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], repo)

        fetched_version = (repo / "version").read_text().strip()
        if fetched_version != tag:
            raise RuntimeError(f"Tag {tag} contains version file {fetched_version!r}")

        if not have_aces:
            DATAMINES_DIR.mkdir(parents=True, exist_ok=True)
            if aces_dir.exists():
                shutil.rmtree(aces_dir)
            shutil.move(repo / "aces.vromfs.bin_u", aces_dir)
            shutil.copy2(repo / "version", aces_dir / "version")

        if update_names_and_images:
            VEHICLE_NAMES_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / "lang.vromfs.bin_u" / "lang" / "units.csv",
                         VEHICLE_NAMES_DIR / "units.csv")
            if VEHICLE_IMAGES_DIR.exists():
                shutil.rmtree(VEHICLE_IMAGES_DIR)
            shutil.copytree(repo / "atlases.vromfs.bin_u" / "units", VEHICLE_IMAGES_DIR)
    return aces_dir
