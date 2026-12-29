# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "pandas>=2.2", "pyarrow", "python-calamine", "mat-io>=1.0"]
# ///
"""Compare the data in this repository with the originals that other people published.

The originals are downloaded from their publishers while the script runs, and
the script only reads this repository. Usage, from its folder::

    uv run tools/check_originals.py                      # small downloads (40 MB)
    uv run tools/check_originals.py --large              # all locust archives (68 GB)
    uv run tools/check_originals.py --bats bats.zip      # the bat archive, downloaded by hand
    uv run tools/check_originals.py --zebras zebra_bearings.csv

``--bats`` takes the zip file from https://data.mendeley.com/datasets/fr48bmnhxj/1
(the site does not allow scripts to download it). ``--zebras`` takes the
original table of bearings, which is not published. The options can be combined.

Every data file gets one result, and the last lines count them:

SAME       the contents are those of the published original. For the locusts, this
           is after the noise filter of the authors' own code (see ``remove_noise``).
KNOWN      it differs from the original, or is not in it, for the reason given.
NOT RUN    there is an original, but its option was not used or its download failed.
NO SOURCE  there is no public original that this script can compare it with.
DIFFERENT  it differs from the original and no reason is known.

The exit code is 1 when a file is DIFFERENT.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

#: Files that are byte-for-byte copies, and where the original is.
COPIES = {
    "beetle_light_pollution/SecurityLightBergsig.txt":
        "https://raw.githubusercontent.com/JJFosterLab/light-pollution/d389b0577074ec00d190dca62c8437e2ee403077"
        "/Behaviour/SecurityLightBergsig.txt",
    "bear_activity/occasions_cbind_Ursus_americanus_seasons.csv":
        "https://raw.githubusercontent.com/FabiolaIannarilli/HMs_Activity/"
        "1757b82812a108eaf52616db95dc6ac32fe81069"
        "/data_output/occasions_cbind_Ursus_americanus_seasons.csv",
    "periwinkle_rotation/periwinkles.csv":
        "https://ndownloader.figshare.com/files/34446077",
}

#: Locust archives on Zenodo: (record, file, folder here, large download).
LOCUST_ARCHIVES = [
    ("14354634", "VR_TwoBands_8cm.zip", "locust_decision", False),
    ("14354634", "VR_TwoBands_50cm.zip", "locust_decision", True),
    ("14353283", "VR_DensityOrder_Part1.zip", "locust_marching", True),
    ("14353283", "VR_DensityOrder_Part2.zip", "locust_marching", True),
    ("14353283", "VR_DensityOrder_Part3.zip", "locust_marching", True),
    ("14354634", "VR_DensityOrder_Part4.zip", "locust_marching", True),
]
#: Largest accepted difference between two locust positions, which are the sum
#: of about 120,000 steps.
POSITION_TOLERANCE = 1e-9

#: SHA-256 of "Data and codes.zip", shown beside the file on its Mendeley Data page.
BATS_SHA256 = "6556ec70b0d8cf676dfa55d3bfd3879568e27a33dc047ce48034637d59c753aa"
BATS_FOLDER = "Data and codes/Data/Atlas data/"
BAT_TABLES = {"bat_homing/dataAll_trackDest.xls": "dataAll_trackDest.mat",
              "bat_homing/all_bats_info.xls": "allBats_trackDest.mat"}

#: The approach frame that the original zebra table used for every flight.
OLD_APPROACH_FRAME = 53_903

UNPUBLISHED_LOCUST = "locust_decision/XY_raw_8cm__20240127_1735.parquet"


class Results:
    """The result of every data file, printed as it is found."""

    def __init__(self) -> None:
        self.found: dict[str, tuple[str, str]] = {}

    def add(self, path: str, result: str, reason: str, show: bool = True) -> None:
        self.found[path] = (result, reason)
        if show:
            print(f"{result:<10} {path}\n           {reason}", flush=True)


# Downloads --------------------------------------------------------------------

def download(url: str, first: int | None = None, last: int | None = None) -> bytes:
    """The bytes at a URL, or the part from ``first`` to ``last``. Tries five times."""
    headers = {"User-Agent": "Python-urllib"}
    if first is not None:
        headers["Range"] = f"bytes={first}-{last}"
    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                    urllib.request.Request(url, headers=headers), timeout=60) as reply:
                data = reply.read()
            if first is None or len(data) == last - first + 1:
                return data
        except OSError as error:
            if attempt == 4:
                raise
            print(f"           trying again after: {error}", flush=True)
        time.sleep(2 ** attempt)
    raise OSError(f"incomplete download of {url}")


def md5(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()


def zenodo_archive(record: str, name: str, folder: Path) -> Path:
    """Download a file of a Zenodo record, unless it is in ``folder`` already,
    and check it against the MD5 checksum that Zenodo publishes for it."""
    entries = json.loads(download(f"https://zenodo.org/api/records/{record}"))["files"]
    (entry,) = [entry for entry in entries if entry["key"] == name]
    size, published = entry["size"], entry["checksum"].removeprefix("md5:")
    path = folder / name
    if not (path.exists() and path.stat().st_size == size):
        print(f"\nDownloading {name} ({size / 1e9:.2f} GB) from Zenodo record {record}", flush=True)
        url = f"https://zenodo.org/api/records/{record}/files/{name}/content"
        part = 32_000_000
        partial = path.with_suffix(".partial")
        with open(partial, "wb") as file, ThreadPoolExecutor(8) as pool:
            starts = range(0, size, part)
            for i in range(0, len(starts), 8):  # eight parts in memory at a time
                for data in pool.map(lambda s: download(url, s, min(s + part, size) - 1),
                                     starts[i:i + 8]):
                    file.write(data)
        partial.rename(path)
    found = md5(path)
    print(f"\n{name}: MD5 {found}, published {published}", flush=True)
    if found != published:
        raise SystemExit(f"{path} is not the published file. Delete it and run this again.")
    return path


# Beetles, bears and periwinkles -------------------------------------------------

def check_copies(results: Results) -> None:
    """Compare the byte-for-byte copies."""
    for path, url in COPIES.items():
        try:
            same = download(url) == (ROOT / path).read_bytes()
        except OSError as error:
            results.add(path, "NOT RUN", f"could not download {url} ({error}). Try again later")
            continue
        results.add(path, "SAME" if same else "DIFFERENT", f"every byte compared with {url}")


# Locusts ----------------------------------------------------------------------

def read_positions(archive: zipfile.ZipFile, name: str) -> np.ndarray:
    """The raw positions of one recording, one row per frame."""
    with archive.open(name) as file:
        next(file)
        if name.endswith("_all.dat"):
            # These files hold the steps, in the two columns before the last one.
            rows = [line.rstrip().rsplit(b" ", 3)[-3:-1] for line in file]
            return -np.cumsum(np.array(rows, dtype="S32").astype(float), axis=0)
        return np.array([line.split()[:2] for line in file], dtype="S32").astype(float)


def remove_noise(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The noise filter of the authors, ``removeNoiseVR`` in ``VR.zip`` of
    https://doi.org/10.5281/zenodo.14355590. It removes steps longer than 0.01,
    then steps whose direction changes by less than 0.0001 radians."""
    dx, dy = np.diff(x), np.diff(y)
    keep = ~(np.hypot(dx, dy) > 0.01)
    x, y = np.cumsum(dx[keep]), np.cumsum(dy[keep])
    if len(x) < 3:
        return x[:0], y[:0]
    dx, dy = np.diff(x), np.diff(y)
    keep = ~(np.abs(np.gradient(np.arctan2(dy, dx) % (2 * np.pi))) < 1e-4)
    return np.cumsum(dx[keep]), np.cumsum(dy[keep])


def compare_recording(task: tuple) -> tuple[str, list[str], str]:
    """Compare one recording of an archive with ours. Returns its name, our
    files that hold it, and what differs (empty if nothing does)."""
    archive_path, name, files = task
    # Folder names are date_time_id_density_order_angle.
    fields = name.split("/")[-2].split("_")
    recording = "_".join(fields[:2])
    with zipfile.ZipFile(archive_path) as archive:
        raw = read_positions(archive, name)
    x, y = remove_noise(raw[:, 0], raw[:, 1])
    if not files:
        return recording, [], "" if not len(x) else "is in the archive but not here"
    ours = pd.concat([pd.read_parquet(ROOT / file, filters=[("fname", "==", recording)])
                      for file in files], ignore_index=True)
    if len(ours) != len(x):
        return recording, files, f"{len(ours)} rows here, {len(x)} from the archive"
    # The authors turn each recording so that the swarm moves in one direction.
    angle = -float(fields[5])
    turned = np.column_stack([x * np.cos(angle) - y * np.sin(angle),
                              x * np.sin(angle) + y * np.cos(angle)])
    largest = np.abs(turned - ours[["X", "Y"]].to_numpy()).max()
    problems = [] if largest <= POSITION_TOLERANCE else [f"positions differ by {largest:.2g}"]
    if "density" in ours:
        if not (ours["density"] == int(float(fields[3]))).all():
            problems.append("density differs")
        if not (ours["order"] == float(fields[4])).all():
            problems.append("order differs")
        if not np.allclose(ours["loss"], 1 - len(x) / len(raw), rtol=0, atol=1e-12):
            problems.append("loss differs")
    return recording, files, ", ".join(problems)


def check_locusts(results: Results, folder: str, archives: list[Path], all_archives: bool) -> None:
    """Compare one locust folder with its archives, in both directions."""
    holds = defaultdict(list)  # recording: our files
    for path in sorted((ROOT / folder).glob("*.parquet")):
        for recording in pd.read_parquet(path, columns=["fname"])["fname"].unique():
            holds[recording].append(path.relative_to(ROOT).as_posix())

    tasks = []
    for archive_path in archives:
        with zipfile.ZipFile(archive_path) as archive:
            names = [name for name in archive.namelist()
                     if name.split("/")[-1] in ("velocities.dat", "velocities_all.dat")]
        tasks += [(archive_path, name, holds.get("_".join(name.split("/")[-2].split("_")[:2]), []))
                  for name in names]
    problems, compared, removed = defaultdict(list), set(), 0
    with ProcessPoolExecutor() as pool:
        for i, (recording, files, problem) in enumerate(pool.map(compare_recording, tasks), 1):
            compared.add(recording)
            removed += not files and not problem
            if problem:
                print(f"DIFFERENT  recording {recording}: {problem}")
                for file in files or [f"{folder}/ (recording {recording})"]:
                    problems[file].append(f"{recording}: {problem}")
            if i % 25 == 0:
                print(f"           {i} of {len(tasks)} recordings", flush=True)
    if removed:
        print(f"           {removed} recordings of the archives are not here, because the "
              "authors' noise filter removes all of their rows")

    ours = defaultdict(list)  # our file: recordings
    for recording, files in holds.items():
        for file in files:
            ours[file].append(recording)
    source = ", ".join(path.name for path in archives)
    same = 0
    for file, recordings in ours.items():
        missing = [recording for recording in recordings if recording not in compared]
        if file == UNPUBLISHED_LOCUST:
            continue
        if problems[file]:
            results.add(file, "DIFFERENT", "; ".join(problems[file]))
        elif missing and all_archives:
            results.add(file, "DIFFERENT", f"not in the archives: {', '.join(missing)}")
        elif not missing:
            results.add(file, "SAME", f"rebuilt from {source}", show=False)
            same += 1
    for file in problems:
        if file not in ours:
            results.add(file, "DIFFERENT", "; ".join(problems[file]))
    print(f"SAME       {same} files of {folder}/, rebuilt from {source}", flush=True)


# Bats -------------------------------------------------------------------------

def plain_column(column: pd.Series) -> pd.Series:
    """A column of a MATLAB table, whose cells can be nested arrays, as numbers or text."""
    def plain(value):
        value = np.asarray(value)
        while value.dtype == object and value.size == 1:
            value = np.asarray(value.item())
        return value.item() if value.size == 1 else np.nan if value.size == 0 else str(value)
    return pd.Series([plain(value) for value in column])


def compare_columns(ours: pd.DataFrame, original: pd.DataFrame) -> list[str]:
    """What differs between two tables, column by column."""
    if len(ours) != len(original):
        return [f"{len(ours)} rows here, {len(original)} in the original"]
    problems = [f"column {name} is not in the original" for name in ours if name not in original]
    problems += [f"column {name} is missing here" for name in original if name not in ours]
    for name in ours.columns.intersection(original.columns):
        a, b = ours[name].reset_index(drop=True), plain_column(original[name])
        if pd.api.types.is_numeric_dtype(a) or pd.api.types.is_bool_dtype(a):
            same = np.array_equal(a.astype(float), b.astype(float), equal_nan=True)
        else:
            same = (a.astype(str) == b.astype(str)).all()
        if not same:
            problems.append(f"column {name} differs")
    return problems


def check_bats(results: Results, path: Path) -> None:
    """Compare the bat tables with the zip file from Mendeley Data."""
    from matio import load_from_mat

    data = path.read_bytes()
    with zipfile.ZipFile(path) as outer:  # "Download all" puts the file in another zip
        inner = [name for name in outer.namelist() if name.endswith("Data and codes.zip")]
        if inner:
            data = outer.read(inner[0])
    found = hashlib.sha256(data).hexdigest()
    print(f"\nData and codes.zip: SHA-256 {found}\n"
          "           Compare it with the one on https://data.mendeley.com/datasets/fr48bmnhxj/1")
    if found != BATS_SHA256:
        raise SystemExit("This is not the published bat archive.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive, TemporaryDirectory() as folder:
        for ours, name in BAT_TABLES.items():
            contents = load_from_mat(archive.extract(BATS_FOLDER + name, folder))
            (original,) = [v for k, v in contents.items() if not k.startswith("__")]
            table = pd.read_excel(ROOT / ours, engine="calamine")
            problems = compare_columns(table, original)
            results.add(ours, "DIFFERENT" if problems else "SAME", "; ".join(problems) or
                        f"all {len(table):,} rows and {table.shape[1]} columns are those of {name}")


# Zebras -----------------------------------------------------------------------

def check_zebras(results: Results, path: Path) -> None:
    """Compare the bearings with the original table, which is not published."""
    approach = pd.read_csv(ROOT / "zebra_group_escape/scare_frames.csv", encoding="utf-8-sig")
    approach = dict(zip(approach["observation"], approach["scare_frame"]))
    key = ["track_number", "frame"]
    original = pd.read_csv(path, encoding="utf-8-sig", usecols=key + ["compass_bearing", "pre_scare"])
    tracks = dict(list(original.groupby("track_number")))
    corrected = 0
    print(f"\n{path.name}: SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
    for file in sorted((ROOT / "zebra_group_escape/raw").glob("*.parquet")):
        ours = pd.read_parquet(file).sort_values("frame", ignore_index=True)
        theirs = tracks.get(file.stem)
        name = file.relative_to(ROOT).as_posix()
        if theirs is None:
            results.add(name, "DIFFERENT", "the track is not in the original")
            continue
        theirs = theirs.sort_values("frame", ignore_index=True)
        (flight,) = ours["observation"].unique()
        before = ours["frame"] < approach[flight]
        if not (len(ours) == len(theirs) and ours["frame"].equals(theirs["frame"])):
            results.add(name, "DIFFERENT", "other frames than in the original")
        elif not np.array_equal(ours["compass_bearing"], theirs["compass_bearing"], equal_nan=True):
            results.add(name, "DIFFERENT", "the bearings differ")
        elif not ours["pre_scare"].equals(before):
            results.add(name, "DIFFERENT", "pre_scare does not follow scare_frames.csv")
        elif not (theirs["pre_scare"].astype(bool) == (ours["frame"] < OLD_APPROACH_FRAME)).all():
            results.add(name, "DIFFERENT", "the original pre_scare is not the known wrong label")
        else:
            changed = int((ours["pre_scare"] != theirs["pre_scare"].astype(bool)).sum())
            results.add(name, "KNOWN" if changed else "SAME",
                        "every bearing is the same, but wrong pre_scare labels were corrected "
                        "in December 2026 (README)" if changed else "all columns", show=False)
            corrected += changed
    print(f"           {corrected:,} pre_scare labels differ from the original, as the README says")


# Every other file -------------------------------------------------------------

def add_known(results: Results) -> None:
    """State the files that have a known difference or no source to compare with."""
    results.add(UNPUBLISHED_LOCUST, "KNOWN",
                "nothing to compare it with: this recording is not in the Zenodo archive. "
                "An author of the study shared it (README)")
    results.add("bat_homing/agamon_hula_lake_outline.geojson", "KNOWN",
                "not compared: it is not from the bat study. It resembles the lake outline in "
                "OpenStreetMap, but is not an exact copy")
    for path in sorted((ROOT / "zebra_group_escape").rglob("*")):
        name = path.relative_to(ROOT).as_posix()
        if path.is_file() and name not in results.found:
            if "/raw/" in name:
                results.add(name, "NO SOURCE", "unpublished. Use --zebras with the original table", show=False)
            elif name.endswith("zebra_bearings_blocks.parquet"):
                results.add(name, "NO SOURCE", "made from raw/ by tools/label_zebra_approach.py "
                            "in jgraving/unwrap", show=False)
            else:
                results.add(name, "NO SOURCE", "first published here. The positions and mosaic of "
                            "observation088 are also at https://doi.org/10.17617/3.emrzgh, which "
                            "this script does not compare", show=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--large", action="store_true",
                        help="also download and compare the large locust archives (68 GB)")
    parser.add_argument("--bats", type=Path, metavar="ZIP", help="the zip file from Mendeley Data")
    parser.add_argument("--zebras", type=Path, metavar="CSV", help="the original zebra_bearings.csv")
    parser.add_argument("--archives", type=Path, default=Path.home() / "unwrap-data-originals",
                        metavar="FOLDER", help="where to keep the Zenodo files (default: %(default)s)")
    options = parser.parse_args()
    options.archives.mkdir(parents=True, exist_ok=True)

    results = Results()
    check_copies(results)
    for folder in ("locust_decision", "locust_marching"):
        wanted = [a for a in LOCUST_ARCHIVES if a[2] == folder and (options.large or not a[3])]
        if wanted:
            paths = [zenodo_archive(record, name, options.archives) for record, name, *_ in wanted]
            check_locusts(results, folder, paths, all_archives=options.large)
    if options.bats:
        check_bats(results, options.bats)
    if options.zebras:
        check_zebras(results, options.zebras)
    print()
    add_known(results)

    listed = [line.split("  ", 1)[1] for line in
              (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()]
    for path in listed:
        if path not in results.found:
            results.add(path, "NOT RUN", "use --bats" if path.startswith("bat") else "use --large",
                        show=False)

    print("\nSummary")
    groups = defaultdict(list)
    for path, (result, reason) in results.found.items():
        groups[path.split("/")[0], result, reason].append(path)
    for (folder, result, reason), paths in sorted(groups.items()):
        print(f"{result:<10} {len(paths):>3} {'file ' if len(paths) == 1 else 'files'} "
              f"{folder}/  {reason}")
    counts = pd.Series([result for result, _ in results.found.values()]).value_counts()
    print("\n" + ", ".join(f"{n} {k}" for k, n in counts.items()), f"of {len(listed)} data files")
    return int("DIFFERENT" in counts)


if __name__ == "__main__":
    sys.exit(main())
