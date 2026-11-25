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
NOT_A_PARK: Final = "This file isn't an OpenRCT2 park."
UNSUPPORTED_PARK_COMPRESSION: Final = "The park uses an unknown compression type ({compression})."
PARK_CHECKSUM_MISMATCH: Final = "The park file is damaged: its checksum doesn't match."
PARK_CHUNK_MISSING: Final = "The park has no object list."
UNKNOWN_DESCRIPTOR_KIND: Final = "The park's object list has an unknown entry type ({kind})."
OBJECT_LIMIT_EXCEEDED: Final = "Too many objects of some types: {details}."
OBJECT_LIMIT_DETAIL: Final = "{object_type} has {count} of {limit} allowed"
DESTINATION_EXISTS: Final = "{path} already exists. Choose another name or allow overwriting."
EXPORT_HELP: Final = "Write a landscape that loads the chosen objects."
EXPORT_TEMPLATE_HELP: Final = "The landscape to start from, for example an empty one you saved in OpenRCT2."
EXPORT_OUTPUT_HELP: Final = "Where to save the new landscape."
EXPORT_LIST_HELP: Final = "A text file with one object file path per line."
EXPORT_OBJECTS_HELP: Final = "Object files to add."
EXPORT_OVERWRITE_HELP: Final = "Replace the output file if it already exists."
EXPORT_REPORT: Final = (
    "Saved {path}: added {added} objects, {present} were already there, {skipped} can't be saved in parks."
)
INDEX_HELP: Final = "Read every object file and remember what it contains, so the editor opens quickly."
INDEX_WORKERS_HELP: Final = "How many files to read at the same time."
INDEX_REPORT: Final = (
    "Catalog ready: {total} object files, {indexed} read now, {unchanged} unchanged, {removed} removed."
)
GROUP_HELP: Final = "Find duplicate files, color variants and look-alike objects in the catalog."
GROUP_REPORT: Final = """Grouped {objects} readable objects:
  {duplicate_groups} sets of copies hold {redundant_copies} extra files you can drop
  {variant_groups} sets of color variants hold {variant_members} extra recolors
  {families} named series
  {with_neighbors} objects have look-alikes"""

ISSUE_UNREADABLE: Final = "The file is damaged or isn't an object, so OpenRCT2 can't load it."
ISSUE_UNSUPPORTED: Final = "OpenRCT2 ignores this kind of old-style object."
ISSUE_MISSING_IMAGES: Final = "Some pictures come from files that aren't installed, so parts will be blank."
ISSUE_MISSING_VIEWS: Final = "Some rotations have no picture."
ISSUE_SAME_IN_EVERY_ROTATION: Final = "It looks the same in every rotation."
ISSUE_TINY: Final = "The picture is only a few pixels, so it may be a placeholder."
ISSUE_STRAY_PIXELS: Final = "There are loose pixels around the picture."
ISSUE_FLICKERING_COLORS: Final = "It uses many animated colors, which can make it flicker in the game."
ISSUE_NOISY: Final = "The picture looks grainy, like a converted photo."
ISSUE_NO_NAME: Final = "It has no name."
