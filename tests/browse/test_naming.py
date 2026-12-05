from objectselector.browse.naming import free_name


def test_free_names_get_the_lowest_free_number() -> None:
    assert free_name("Village", set()) == "Village"
    assert free_name("Village", {"village", "Village 2"}) == "Village 3"
