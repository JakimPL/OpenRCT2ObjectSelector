from dataclasses import dataclass
from pathlib import Path

from objectselector import messages
from objectselector.errors import DestinationExistsError, ObjectLimitError
from objectselector.export.injection import (
    InjectionOptions,
    InjectionReport,
    Outcome,
    Wanted,
    apply_plan,
    plan_injection,
)
from objectselector.export.park_state import Identify, read_park_state
from objectselector.formats.park.container import ParkContainer, read_park, write_park


@dataclass(frozen=True)
class Injection:
    """A park with a selection worked into it, the account of what changed, and how sure the ride reading was."""

    park: ParkContainer
    report: InjectionReport
    rides_exact: bool


@dataclass(frozen=True)
class InjectionRequest:
    """What to work into a park: the selection, the options, and how the caller knows the park's objects."""

    wanted: Wanted
    options: InjectionOptions
    identify: Identify


def inject(container: ParkContainer, request: InjectionRequest) -> Injection:
    """Brings a park in line with a selection in memory; the caller decides whether to write it."""
    read = read_park_state(container, request.identify)
    plan = plan_injection(read.state, request.wanted, request.options)
    return Injection(park=apply_plan(container, plan), report=plan.report, rides_exact=read.rides_exact)


def check_room(report: InjectionReport) -> None:
    """Stops an export that could not place every kept object."""
    left_out = report.of(Outcome.OVER_LIMIT)
    if left_out:
        raise ObjectLimitError(messages.OBJECTS_WITHOUT_ROOM.format(count=len(left_out), names=", ".join(left_out[:5])))


def export_park(*, source: Path, destination: Path, request: InjectionRequest, overwrite: bool) -> Injection:
    """Writes a copy of a landscape, scenario or saved game with a selection worked into it.

    Raises:
        DestinationExistsError: the destination exists and ``overwrite`` is off.
        ObjectLimitError: the park has no free slot for some kept object.
    """
    if destination.exists() and not overwrite:
        raise DestinationExistsError(destination)
    injection = inject(read_park(source.read_bytes()), request)
    check_room(injection.report)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(write_park(injection.park))
    return injection
