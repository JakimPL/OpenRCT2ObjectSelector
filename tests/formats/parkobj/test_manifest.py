from objectselector.formats.parkobj.manifest import ImageEntry, ParkObjectManifest
from objectselector.objects.types import ObjectType


def test_manifest_accepts_single_values_and_alternative_keys() -> None:
    manifest = ParkObjectManifest.model_validate(
        {
            "id": "author.scenery_small.bench",
            "objectType": "scenery_small",
            "version": 1.5,
            "author": "Someone",
            "SourceGame": "custom",
            "strings": {"name": {"en-GB": "Bench", "en-US": "Bench (US)"}},
            "properties": {"sceneryGroup": "author.scenery_group.park"},
            "images": "$LGX:images.dat[0..3]",
        }
    )
    assert manifest.object_type == ObjectType.SMALL_SCENERY
    assert manifest.version == "1.5"
    assert manifest.authors == ("Someone",)
    assert manifest.source_games == ("custom",)
    assert manifest.name == "Bench (US)"
    assert manifest.scenery_group == "author.scenery_group.park"
    assert manifest.images == ("$LGX:images.dat[0..3]",)


def test_manifest_reads_image_entries() -> None:
    manifest = ParkObjectManifest.model_validate(
        {
            "id": "a.b.c",
            "objectType": "scenery_wall",
            "authors": None,
            "strings": {"name": {"fr-FR": "Mur"}},
            "images": [{"path": "sheet.png", "srcX": 4, "srcWidth": 8, "srcHeight": 8, "palette": "keep"}],
        }
    )
    entry = manifest.images[0]
    assert isinstance(entry, ImageEntry)
    assert entry.source_x == 4 and entry.keeps_palette
    assert manifest.name == "Mur"
    assert manifest.authors == ()
    assert manifest.scenery_group is None


def test_manifest_without_name() -> None:
    manifest = ParkObjectManifest.model_validate({"id": "a.b.c", "objectType": "water"})
    assert manifest.name is None
