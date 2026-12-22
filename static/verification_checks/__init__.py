"""Independent fictional verification computations."""

from .core import CHECKS as core
from .geometry import CHECKS as geometry
from .measure import CHECKS as measure
from .time_archive import CHECKS as time_archive
from .table import CHECKS as table

CHECKS = {}
for group in (core, geometry, measure, time_archive, table):
    if CHECKS.keys() & group.keys():
        raise ValueError("Duplicate verification checker")
    CHECKS.update(group)
