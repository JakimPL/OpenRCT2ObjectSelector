import io
import zipfile
from typing import Final

MANIFEST_NAME: Final = "object.json"
ZIP_TIMESTAMP: Final = (1980, 1, 1, 0, 0, 0)


def write_park_object(manifest: bytes, files: dict[str, bytes]) -> bytes:
    """Packs ``object.json`` and the files it refers to into a ``.parkobj`` archive.

    Entries are sorted and carry a fixed timestamp, so the same object always gives the same bytes and an unchanged
    object is recognized by its bytes and left as it is.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted({MANIFEST_NAME: manifest, **files}.items()):
            archive.writestr(zipfile.ZipInfo(name, date_time=ZIP_TIMESTAMP), data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()
