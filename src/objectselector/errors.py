from pathlib import Path

from objectselector import messages


class SelectorError(Exception):
    """Base class for failures the command line reports to the user as a plain message."""


class GamePathMissingError(SelectorError):
    def __init__(self, config_file: Path) -> None:
        super().__init__(messages.GAME_PATH_MISSING.format(config_file=config_file))


class ObjectFormatError(SelectorError):
    """Raised when an object or image file holds data the readers can't decode."""


class TruncatedDataError(ObjectFormatError):
    def __init__(self, *, position: int, requested: int, available: int) -> None:
        super().__init__(messages.TRUNCATED_DATA.format(position=position, requested=requested, available=available))


class UnknownEncodingError(ObjectFormatError):
    def __init__(self, encoding: int) -> None:
        super().__init__(messages.UNKNOWN_ENCODING.format(encoding=encoding))


class CorruptChunkError(ObjectFormatError):
    def __init__(self, position: int) -> None:
        super().__init__(messages.CORRUPT_CHUNK.format(position=position))


class ImageReferenceError(ObjectFormatError):
    def __init__(self, reference: str) -> None:
        super().__init__(messages.BAD_IMAGE_REFERENCE.format(reference=reference))


class MissingImageSourceError(ObjectFormatError):
    def __init__(self, reference: str) -> None:
        super().__init__(messages.MISSING_IMAGE_SOURCE.format(reference=reference))


class UnknownObjectTypeError(ObjectFormatError):
    def __init__(self, type_code: int) -> None:
        super().__init__(messages.UNKNOWN_OBJECT_TYPE.format(type_code=type_code))


class UnsupportedObjectError(ObjectFormatError):
    def __init__(self, object_type: str) -> None:
        super().__init__(messages.UNSUPPORTED_OBJECT.format(object_type=object_type))


class ParkFormatError(SelectorError):
    """Raised when a park file can't be read or doesn't have the expected structure."""


class ObjectLimitError(SelectorError):
    def __init__(self, details: str) -> None:
        super().__init__(messages.OBJECT_LIMIT_EXCEEDED.format(details=details))


class DestinationExistsError(SelectorError):
    def __init__(self, path: Path) -> None:
        super().__init__(messages.DESTINATION_EXISTS.format(path=path))


class UnknownSelectionError(SelectorError):
    def __init__(self, identifier: int) -> None:
        super().__init__(messages.UNKNOWN_SELECTION.format(identifier=identifier))


class SelectionExistsError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.SELECTION_EXISTS.format(name=name))


class InvalidThemeDecisionError(SelectorError):
    def __init__(self, decision: str) -> None:
        super().__init__(messages.INVALID_THEME_DECISION.format(decision=decision))


class UnknownCustomThemeError(SelectorError):
    def __init__(self, key: str) -> None:
        super().__init__(messages.UNKNOWN_CUSTOM_THEME)
        self.key = key


class CustomThemeExistsError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.CUSTOM_THEME_EXISTS.format(name=name))


class UnknownCustomPaletteError(SelectorError):
    def __init__(self, key: str) -> None:
        super().__init__(messages.UNKNOWN_CUSTOM_PALETTE)
        self.key = key


class CustomPaletteExistsError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.CUSTOM_PALETTE_EXISTS.format(name=name))


class NotAPaletteError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.NOT_A_PALETTE.format(name=name))


class NotAdoptablePaletteError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.NOT_ADOPTABLE_PALETTE.format(name=name))


class NoPictureError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.NO_PICTURE.format(name=name))


class NoRideColorsError(SelectorError):
    def __init__(self) -> None:
        super().__init__(messages.NO_RIDE_COLORS)


class NotThemeableError(SelectorError):
    def __init__(self, names: list[str]) -> None:
        super().__init__(messages.NOT_THEMEABLE.format(names=", ".join(names)))


class IconNotMemberError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.ICON_NOT_MEMBER.format(name=name))


class NotAdoptableError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.NOT_ADOPTABLE.format(name=name))


class UnknownObjectError(SelectorError):
    def __init__(self, key: str) -> None:
        super().__init__(messages.UNKNOWN_OBJECT.format(key=key))


class InvalidParkNameError(SelectorError):
    def __init__(self) -> None:
        super().__init__(messages.INVALID_PARK_NAME)


class NoFileManagerError(SelectorError):
    def __init__(self) -> None:
        super().__init__(messages.NO_FILE_MANAGER)


class RemoteRevealError(SelectorError):
    def __init__(self) -> None:
        super().__init__(messages.REMOTE_REVEAL)


class UnknownParkError(SelectorError):
    def __init__(self, name: str) -> None:
        super().__init__(messages.UNKNOWN_PARK.format(name=name))


class NotRemovableError(SelectorError):
    """Raised for objects that ship with OpenRCT2, or have a copy that does; the library keeps those."""

    def __init__(self, names: tuple[str, ...]) -> None:
        match names:
            case (name,):
                super().__init__(messages.NOT_REMOVABLE.format(name=name))
            case _:
                super().__init__(messages.NONE_REMOVABLE.format(count=len(names)))


class OutsideObjectFolderError(SelectorError):
    def __init__(self, path: Path) -> None:
        super().__init__(messages.OUTSIDE_OBJECT_FOLDER.format(path=path))
