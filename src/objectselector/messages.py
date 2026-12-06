from typing import Final

PROGRAM_DESCRIPTION: Final = "Group, review and select OpenRCT2 objects, then export them to a landscape."
USER_DIRECTORY_HELP: Final = "Your OpenRCT2 folder, the one that contains config.ini and the object folder."
INSTALL_DIRECTORY_HELP: Final = "The folder where OpenRCT2 is installed."
CACHE_DIRECTORY_HELP: Final = "Where the selector keeps its catalog and thumbnails."
DATA_DIRECTORY_HELP: Final = "Where the selector keeps your selections."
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
Selector cache:       {cache_directory}
Your selections:      {data_directory}"""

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
PARK_TILES_DAMAGED: Final = "The park's map is cut short, so the file is damaged."
UNKNOWN_DESCRIPTOR_KIND: Final = "The park's object list has an unknown entry type ({kind})."
OBJECT_LIMIT_EXCEEDED: Final = "Too many objects of some types: {details}."
OBJECT_LIMIT_DETAIL: Final = "{object_type} has {count} of {limit} allowed"
DESTINATION_EXISTS: Final = "{path} already exists. Choose another name or allow overwriting."
EXPORT_HELP: Final = "Write a copy of a landscape, scenario or saved game that also loads the chosen objects."
EXPORT_TEMPLATE_HELP: Final = "The park to start from: a landscape, scenario or saved game."
EXPORT_OUTPUT_HELP: Final = "Where to save the new park."
EXPORT_LIST_HELP: Final = "A text file with one object file path per line."
EXPORT_OBJECTS_HELP: Final = "Object files to add."
EXPORT_OVERWRITE_HELP: Final = "Replace the output file if it already exists."
EXPORT_RESEARCH_HELP: Final = "Queue new rides and themes for research instead of making them available at once."
EXPORT_REMOVE_UNUSED_HELP: Final = "Remove objects the park loads but uses nowhere."
EXPORT_DRY_RUN_HELP: Final = "Show what would change and write nothing."
EXPORT_REPORT: Final = (
    "{path}: added {added} objects, removed {removed}; {present} were already there and {skipped} can't be saved."
)
EXPORT_PREVIEW: Final = "Nothing was written."
OBJECTS_WITHOUT_ROOM: Final = "The park has no free slot for {count} kept objects, starting with: {names}."
INDEX_HELP: Final = "Read every object file and remember what it contains, so the editor opens quickly."
INDEX_WORKERS_HELP: Final = "How many files to read at the same time."
INDEX_REPORT: Final = (
    "Catalog ready: {total} object files, {indexed} read now, {unchanged} unchanged, {removed} removed."
)
GROUP_HELP: Final = "Find duplicate files, color variants and look-alike objects in the catalog."
GROUPING_CURRENT: Final = "Your objects are the same as last time, so their groups are ready."
GROUP_REPORT: Final = """Grouped {objects} readable objects:
  {duplicate_groups} sets of copies hold {redundant_copies} extra files you can drop
  {variant_groups} sets of color variants hold {variant_members} extra recolors
  {families} named series
  {with_neighbors} objects have look-alikes
  {themes} themes hold objects"""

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
ISSUE_NO_PREVIEW: Final = "The preview picture is missing or blank."
ISSUE_MISSING_CAR_IMAGES: Final = "The file holds fewer car pictures than this ride's cars need."
ISSUE_UNKNOWN_RIDE_TYPE: Final = "The game does not know this kind of ride."
UNKNOWN_SELECTION: Final = "There is no selection number {identifier}."
SELECTION_EXISTS: Final = "A selection called “{name}” already exists."
INVALID_THEME_DECISION: Final = "A theme can only be kept or rejected, not “{decision}”."
UNKNOWN_OBJECT: Final = "The selector doesn't know the object or theme “{key}”. Try indexing again."
DEFAULT_SELECTION_NAME: Final = "My park"
UNKNOWN_CUSTOM_THEME: Final = "That theme of yours no longer exists. It may have been deleted in another window."
CUSTOM_THEME_EXISTS: Final = "You already have a theme called “{name}”."
NOT_THEMEABLE: Final = "Only scenery can join a theme. These can’t: {names}."
ICON_NOT_MEMBER: Final = "“{name}” isn’t in this theme, so it can’t be its picture."
NOT_ADOPTABLE: Final = "“{name}” wasn’t made with Object Selector, so it can’t become a theme of yours."
UNKNOWN_CUSTOM_PALETTE: Final = "That palette of yours no longer exists. It may have been deleted in another window."
CUSTOM_PALETTE_EXISTS: Final = "You already have a palette called “{name}”."
NOT_A_PALETTE: Final = "“{name}” isn’t a palette, so a palette can’t start from it."
NOT_ADOPTABLE_PALETTE: Final = "“{name}” wasn’t made with Object Selector, so it can’t become a palette of yours."
NO_PICTURE: Final = "“{name}” has no picture to try the palette on."
NO_RIDE_COLORS: Final = "Your OpenRCT2 installation has no palette file, so the ride colors can't be shown."
NO_FILE_MANAGER: Final = "No program to open folders was found on this computer."
REMOTE_REVEAL: Final = "The folder can only be opened on the computer running the editor."
NEW_PALETTE_NAME: Final = "New palette"
COPY_PALETTE_NAME: Final = "Copy of {name}"

OBJECT_TYPE_NAMES: Final[dict[str, str]] = {
    "ride": "Ride or stall",
    "scenery_small": "Small scenery",
    "scenery_large": "Large scenery",
    "scenery_wall": "Wall",
    "footpath_banner": "Banner",
    "footpath_legacy": "Footpath",
    "footpath_item": "Path addition",
    "scenery_group": "Theme",
    "park_entrance": "Park entrance",
    "water": "Water",
    "scenario_meta": "Scenario text",
    "terrain_surface": "Terrain surface",
    "terrain_edge": "Terrain edge",
    "station": "Station",
    "music": "Music",
    "footpath_surface": "Footpath surface",
    "footpath_railings": "Footpath railings",
    "audio": "Sounds",
    "peep_names": "Guest names",
    "peep_animations": "Guest animations",
    "climate": "Climate",
}
DESCRIPTION_TILES: Final = "{count} tiles"
DESCRIPTION_HEIGHT: Final = "{height} units tall"
DESCRIPTION_RECOLORABLE: Final = "recolorable in {count} places"
DESCRIPTION_CAR_RANGE: Final = "{minimum} to {maximum} cars per train"
DESCRIPTION_CARS: Final = "{count} cars per train"
DESCRIPTION_SEATS: Final = "{count} seats per car"
DESCRIPTION_ONE_SEAT: Final = "1 seat per car"
DESCRIPTION_SELLS: Final = "sells {items}"
DESCRIPTION_QUEUE: Final = "queue line"
DESCRIPTION_EDITOR_ONLY: Final = "scenario editor only"
DESCRIPTION_POLE_SUPPORTS: Final = "pole supports"
DESCRIPTION_BOX_SUPPORTS: Final = "box supports"
INVALID_PARK_NAME: Final = (
    "A landscape name can't contain slashes, colons or other characters Windows doesn't allow in file names."
)
SERVE_HELP: Final = "Open the editor in your web browser."
SERVE_PORT_HELP: Final = "The port the editor listens on."
SERVE_READY: Final = "The editor is running at {url} – press Ctrl+C to stop it."
SERVE_EXPOSE_HELP: Final = "Let other devices on your network open the editor."
SERVE_OPEN_HELP: Final = "Open the editor in your default browser once it is running."
START_HELP: Final = "Read your objects, group them and open the editor in your browser, all in one step."
START_ALREADY_RUNNING: Final = "The editor is already running at {url}. Opening it in your browser."
START_CLOSE_HINT: Final = "Keep this window open while you use the editor. Close it to stop the editor."
PRESS_ENTER_TO_CLOSE: Final = "Press Enter to close this window."
SERVE_EXPOSED: Final = """Other devices on your network can open it at {url}.
The editor has no password: anyone who can reach that address can change your selections and write landscapes.
Use this only on a network you trust."""
WEB_BUILD_MISSING: Final = "The editor's web page hasn't been built yet. Run “just web” first."
UNKNOWN_PARK: Final = "There is no park called “{name}” in your landscape, save or scenario folders."
NOT_REMOVABLE: Final = "“{name}” comes with OpenRCT2, so it stays in the library."
NONE_REMOVABLE: Final = "All {count} objects come with OpenRCT2, so they stay in the library."
OUTSIDE_OBJECT_FOLDER: Final = "“{path}” isn't in your OpenRCT2 object folder, so the selector leaves it where it is."
