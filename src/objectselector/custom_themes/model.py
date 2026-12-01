from pydantic import BaseModel, ConfigDict

from objectselector.custom_themes.keys import custom_key


class CustomTheme(BaseModel):
    """A theme the user put together from objects, shared by every selection.

    Members are object keys in the order they were added. ``icon`` names the member whose picture becomes the
    theme's tab in the game, or ``None`` to use the first member.
    """

    model_config = ConfigDict(frozen=True)

    token: str
    name: str
    icon: str | None
    members: tuple[str, ...]

    @property
    def key(self) -> str:
        return custom_key(self.token)


class MembershipReversal(BaseModel):
    """Puts an object back in or out of a theme while it is still where the change being undone left it."""

    model_config = ConfigDict(frozen=True)

    restore: bool
    expected: bool
