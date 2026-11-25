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

TRUNCATED_DATA: Final = (
    "The file ends too early: needed {requested} bytes at position {position}, but only {available} are left."
)
UNKNOWN_ENCODING: Final = "The object uses an unknown compression type ({encoding})."
CORRUPT_CHUNK: Final = "The object data is damaged near position {position}."
BAD_IMAGE_REFERENCE: Final = "The image reference '{reference}' isn't in a format the selector understands."
MISSING_IMAGE_SOURCE: Final = "The image source for '{reference}' couldn't be found."
UNKNOWN_OBJECT_TYPE: Final = "The object has an unknown type number ({type_code})."
UNSUPPORTED_OBJECT: Final = "OpenRCT2 doesn't load objects of this kind from old-style files ({object_type})."
