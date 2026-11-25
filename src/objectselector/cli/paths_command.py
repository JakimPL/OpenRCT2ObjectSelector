from objectselector import messages
from objectselector.settings.model import Settings


def describe_paths(settings: Settings) -> str:
    return messages.PATHS_REPORT.format(
        user_directory=settings.openrct2.user_directory,
        install_directory=settings.openrct2.install_directory,
        object_directory=settings.openrct2.object_directory,
        vanilla_object_directory=settings.openrct2.vanilla_object_directory,
        game_directory=settings.rct2.game_directory,
        landscape_directory=settings.openrct2.landscape_directory,
        quarantine_directory=settings.openrct2.quarantine_directory,
        cache_directory=settings.cache.cache_directory,
        data_directory=settings.data.data_directory,
    )


def run_paths(settings: Settings) -> int:
    print(describe_paths(settings))
    return 0
