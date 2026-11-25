from typing import Final

PROGRAM_DESCRIPTION: Final = "Group, review and select OpenRCT2 objects, then export them to a landscape."
USER_DIRECTORY_HELP: Final = "Your OpenRCT2 folder, the one that contains config.ini and the object folder."
INSTALL_DIRECTORY_HELP: Final = "The folder where OpenRCT2 is installed."
CACHE_DIRECTORY_HELP: Final = "Where the selector keeps its catalog and thumbnails."
PATHS_HELP: Final = "Show the folders the selector will use."

GAME_PATH_MISSING: Final = (
    "Could not find the RollerCoaster Tycoon 2 folder in {config_file}. Start OpenRCT2 once and choose it there."
)
PATHS_REPORT: Final = """OpenRCT2 folder:      {user_directory}
OpenRCT2 install:     {install_directory}
Custom objects:       {object_directory}
Built-in objects:     {vanilla_object_directory}
RCT2 folder:          {game_directory}
Landscapes:           {landscape_directory}
Quarantine:           {quarantine_directory}
Selector cache:       {cache_directory}"""
