import dataclasses
from dataclasses import dataclass, MISSING
from typing import (
    Literal,
    Mapping,
    NotRequired,
    ReadOnly,
    TypedDict,
)


@dataclass
class ArchipelagoJson:
    game: str
    authors: list[str]
    minimum_ap_version: str
    maximum_ap_version: str | None = None
    version: int = 7
    compatible_version: int = 7


@dataclass
class WorldData:
    game: "GameData"
    items: list["ItemData"]
    locations: list["LocationData"]
    events: list["EventData"]
    options: "OptionsData"


class GameData(TypedDict):
    game: str
    creator: str
    filler_item_name: NotRequired[str]
    glitches_item_name: NotRequired[str]
    starting_items: NotRequired[list["StartingItemData"]]
    death_link: NotRequired[bool]
    starting_index: NotRequired[int]
    unused_goals_are_locations: NotRequired[bool]


class StartingItemData(TypedDict):
    items: NotRequired[list[str]]
    item_categories: NotRequired[list[str]]
    random: NotRequired[int]
    if_previous_item: NotRequired[list[str]]
    yaml_option: NotRequired[list[str]]


WithSortKey = TypedDict("WithSortKey", {"sort-key": NotRequired[str]})


class ItemData(WithSortKey):
    name: str
    category: NotRequired[list[str]]
    progression: NotRequired[bool]
    progression_skip_balancing: NotRequired[bool]
    useful: NotRequired[bool]
    filler: NotRequired[bool]
    count: NotRequired[int]
    value: NotRequired[dict[str, int]]
    early: NotRequired[bool | int]
    local_early: NotRequired[bool | int]
    # sort-key: NotRequired[str]


class LocationData(WithSortKey):
    name: str
    requires: NotRequired[str]
    category: NotRequired[list[str]]
    prehint: NotRequired[bool]
    victory: NotRequired[bool]
    place_item: NotRequired[list[str]]
    place_item_category: NotRequired[list[str]]
    dont_place_item: NotRequired[list[str]]
    dont_place_item_category: NotRequired[list[str]]


class EventData(TypedDict):
    name: str
    """The name of the event. Event names do not need to be unique."""

    category: NotRequired[list[str]]
    """A list of categories to be applied to this event."""

    copy_location: NotRequired[str]
    """Copies all information from the named location."""

    requires: NotRequired[str]
    """A boolean logic string that describes the required items, counts, etc. needed to trigger this event."""

    region: NotRequired[str]
    """The name of the region this event is part of."""

    visible: NotRequired[bool]
    """Should this event be visible in the client?"""


class OptionsData(TypedDict):
    core: "CoreOptionsData"
    user: Mapping[str, "UserOptionData"]


class CoreOptionsData(TypedDict):
    goal: NotRequired[object]  # TODO
    death_link: NotRequired[object]  # TODO
    filler_traps: NotRequired[object]  # TODO


type UserOptionData = ToggleOptionData | ChoiceOptionData | RangeOptionData


class BaseUserOptionArgs(TypedDict):
    group: NotRequired[str]
    visibility: NotRequired[list[Literal["simple_ui", "complex_ui", "template"]]]


class BaseUserOptionData(BaseUserOptionArgs):
    type: ReadOnly[str]
    description: str | list[str]


class ToggleOptionData(BaseUserOptionData):
    type: Literal["Toggle"]
    default: bool


class ChoiceOptionData(BaseUserOptionData):
    type: Literal["Choice"]
    default: int
    values: NotRequired[dict[str, int]]
    allow_custom_values: NotRequired[bool]


class RangeOptionData(TypedDict):
    type: Literal["Range"]
    description: str | list[str]
    group: NotRequired[str]
    visibility: NotRequired[list[Literal["simple_ui", "complex_ui", "template"]]]

    range_start: int
    range_end: int
    default: int
    values: NotRequired[dict[str, int]]


def range_option(
    description: str | list[str],
    range_start: int,
    range_end: int,
    default: int,
):
    return RangeOptionData(
        type="Range",
        description=description,
        range_start=range_start,
        range_end=range_end,
        default=default,
    )
