from pydantic import BaseModel, ConfigDict

from objectselector.export.injection import KeptPassive, NewRides, UnusedUndecided, UsedUndecided


class ExportSettings(BaseModel):
    """How a selection was last set up for export: the park to start from, the new park's name and the options.

    ``park`` names a park as ``folder/file``; the park may have been moved or deleted since.
    """

    model_config = ConfigDict(frozen=True)

    park: str
    name: str
    new_rides: NewRides
    unused_undecided: UnusedUndecided
    used_undecided: UsedUndecided
    kept_passive: KeptPassive
