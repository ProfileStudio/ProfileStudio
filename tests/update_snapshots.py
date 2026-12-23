"""Rewrites every reference under tests/snapshots/ with what the generator produces now.

    python -m tests.update_snapshots

This is the only way the references change: running the tests never writes them. Review the diff
before committing it, because every changed line is a visible change to somebody's profile.
"""
import shutil
import sys

from tests import snapshots


def main():
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    if snapshots.SNAPSHOTS.is_dir():
        shutil.rmtree(snapshots.SNAPSHOTS)  # drops references of scenarios that no longer exist
    # bases first: a variant only stores what differs from them
    for name in sorted(snapshots.SCENARIOS, key=lambda n: snapshots.SCENARIOS[n].base is not None):
        snapshots.write(name)
    files = [p for p in snapshots.SNAPSHOTS.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print(f"{len(snapshots.SCENARIOS)} scenarios, {len(files)} files, {size // 1024} KB in {snapshots.SNAPSHOTS}")


if __name__ == "__main__":
    main()
