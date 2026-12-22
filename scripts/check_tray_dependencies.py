"""Fail if the reviewed Windows build contains retired tray dependencies."""
from importlib import metadata, util
import re

REMOVED_DISTRIBUTIONS = frozenset({"pillow", "pystray", "six"})
REMOVED_MODULES = ("PIL", "pystray", "six")


def installed_removed(distributions):
    return sorted({str(dist.metadata.get("Name", "")).lower()
                   for dist in distributions
                   if re.sub(r"[-_.]+", "-", str(dist.metadata.get("Name", ""))).lower()
                   in REMOVED_DISTRIBUTIONS})


def verify(distributions=None, find_spec=util.find_spec):
    present = installed_removed(metadata.distributions() if distributions is None else distributions)
    modules = [name for name in REMOVED_MODULES if find_spec(name) is not None]
    if present or modules:
        raise ValueError("Retired tray distributions or modules present: " + ", ".join(present + modules))


if __name__ == "__main__":
    verify()
    print("Verified retired tray distributions and import roots are absent")
