import logging
from pathlib import Path

from objectselector import messages
from objectselector.cli.arguments import Arguments
from objectselector.export.park_export import export_park
from objectselector.objects.identify import reference_for_file
from objectselector.settings.model import Settings

logger = logging.getLogger(__name__)


def listed_paths(list_file: Path) -> list[Path]:
    lines = list_file.read_text(encoding="utf-8").splitlines()
    return [Path(line.strip()) for line in lines if line.strip()]


def run_export(settings: Settings, arguments: Arguments) -> int:
    paths = list(arguments.objects)
    if arguments.object_list is not None:
        paths.extend(listed_paths(arguments.object_list))
    logger.info("Reading %d object files", len(paths))
    selection = [reference_for_file(path) for path in paths]
    destination = settings.openrct2.landscape_path(arguments.output)
    template = arguments.template if arguments.template is not None else settings.openrct2.default_template
    logger.info("Writing %s from %s", destination, template)
    report = export_park(template=template, destination=destination, selection=selection, overwrite=arguments.overwrite)
    print(
        messages.EXPORT_REPORT.format(
            path=destination, added=report.added_total, present=report.already_present, skipped=report.skipped
        )
    )
    return 0
