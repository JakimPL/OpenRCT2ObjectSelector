import logging
from pathlib import Path

from objectselector import messages
from objectselector.cli.arguments import Arguments
from objectselector.export.injection import (
    Addition,
    InjectionOptions,
    KeptPassive,
    NewRides,
    Outcome,
    UnusedUndecided,
    UsedUndecided,
    Wanted,
    Wish,
)
from objectselector.export.park_export import InjectionRequest, check_room, export_park, inject
from objectselector.export.park_state import file_name, identify_by_reference
from objectselector.formats.park.container import read_park
from objectselector.objects.identify import reference_for_file
from objectselector.settings.model import Settings

logger = logging.getLogger(__name__)


def listed_paths(list_file: Path) -> list[Path]:
    lines = list_file.read_text(encoding="utf-8").splitlines()
    return [Path(line.strip()) for line in lines if line.strip()]


def wanted_files(paths: list[Path]) -> Wanted:
    """Treats the given object files as kept objects, known by their exact file identity.

    Rides and themes carry no research facts here, so the game decides how they become available.
    """
    references = [reference_for_file(path) for path in paths]
    additions = tuple(
        Addition(
            object_type=reference.object_type,
            identity=reference.key,
            name=file_name(reference),
            reference=reference,
            research=None,
        )
        for reference in references
    )
    return Wanted(wishes={addition.identity: Wish.KEEP for addition in additions}, additions=additions)


def options_from(arguments: Arguments) -> InjectionOptions:
    return InjectionOptions(
        new_rides=NewRides.RESEARCH if arguments.research else NewRides.AVAILABLE,
        unused_undecided=UnusedUndecided.REMOVE if arguments.remove_unused else UnusedUndecided.KEEP,
        used_undecided=UsedUndecided.LEAVE,
        kept_passive=KeptPassive.LEAVE,
    )


def run_export(settings: Settings, arguments: Arguments) -> int:
    paths = list(arguments.objects)
    if arguments.object_list is not None:
        paths.extend(listed_paths(arguments.object_list))
    logger.info("Reading %d object files", len(paths))
    request = InjectionRequest(
        wanted=wanted_files(paths), options=options_from(arguments), identify=identify_by_reference
    )
    destination = settings.openrct2.landscape_path(arguments.output)
    source = arguments.template if arguments.template is not None else settings.openrct2.default_template
    if arguments.dry_run:
        logger.info("Checking %s", source)
        injection = inject(read_park(source.read_bytes()), request)
        check_room(injection.report)
    else:
        logger.info("Writing %s from %s", destination, source)
        injection = export_park(source=source, destination=destination, request=request, overwrite=arguments.overwrite)
    report = injection.report
    print(
        messages.EXPORT_REPORT.format(
            path=destination,
            added=len(report.of(Outcome.ADDED)) + len(report.of(Outcome.REPLACED)),
            removed=len(report.of(Outcome.REMOVED)),
            present=report.already_present,
            skipped=report.skipped + len(report.of(Outcome.OLD_PATH)),
        )
    )
    if arguments.dry_run:
        print(messages.EXPORT_PREVIEW)
    return 0
