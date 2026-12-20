from dataclasses import dataclass
import dataclasses
from functools import cache
import os
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
from typing import (
    Literal,
    Mapping,
    NotRequired,
    ReadOnly,
    TypedDict,
)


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


@dataclass
class ArchipelagoJson:
    game: str
    authors: list[str]
    version: int = 7
    compatible_version: int = 7


@cache
def __load_songs():
    songs_by_category: dict[str, list[str]] = {}

    with open("data/songs.txt") as f:
        current_cat = ""
        for line in f.readlines():
            line = line.strip()
            if line == "":
                continue

            if line.startswith("##"):
                current_cat = line[2:].strip()
            else:
                if current_cat not in songs_by_category:
                    songs_by_category[current_cat] = []
                songs_by_category[current_cat].append(line.strip())

    return songs_by_category


def __generate_world_data() -> "WorldData":
    songs_by_category = __load_songs()

    total_song_count = len(
        [song for song_list in songs_by_category.values() for song in song_list]
    )

    songs_category = "Songs"

    game = GameData(
        game="InFalsus",
        creator="MapleLeaf",
        filler_item_name="False Remnant",
        starting_items=[
            StartingItemData(
                item_categories=[songs_category],
                random=1,
            )
        ],
    )

    required_remnant_percentage_option = "required_remnant_percentage"
    user_options = {
        "song_count": range_option(
            "The total number of songs you'll have in your multiworld (including your goal song)",
            range_start=5,
            range_end=total_song_count,
            default=50,
        ),
        required_remnant_percentage_option: range_option(
            "The percentage of remnants required to complete your multiworld",
            range_start=0,
            range_end=100,
            default=80,
        ),
    }

    items = list[ItemData]()
    locations = list[LocationData]()

    remnant = ItemData(
        name="Remnant",
        category=["Remnants"],
        progression=True,
    )
    items.append(remnant)

    completed_goal_song = ItemData(
        name="Completed Goal Song",
        count=2,
        progression=True,
    )
    items.append(completed_goal_song)

    locations.append(
        LocationData(
            name="Unlock Goal Song",
            category=["(Goal)"],
            requires=(
                "{OptionCountPercent(%s, %s)}"
                % (remnant["name"], required_remnant_percentage_option)
            ),
        )
    )

    locations.append(
        LocationData(
            name="Completed Goal Song",
            category=["(Goal Completion)"],
            victory=True,
            requires=f"|{completed_goal_song['name']}|",
        )
    )

    for category, songs in __load_songs().items():
        for song in songs:
            item = ItemData(
                name=song,
                category=[songs_category, category],
                progression=True,
            )
            items.append(item)

            for i in range(2):
                locations.append(
                    LocationData(
                        name=f"{song} - {i + 1}",
                        category=[songs_category, category],
                        requires=f"|{item['name']}|",
                    )
                )

    return WorldData(
        game=game,
        items=items,
        locations=locations,
        options=OptionsData(
            core=CoreOptionsData(),
            user=user_options,
        ),
    )


def __main():
    world_data = __generate_world_data()

    ap_json = ArchipelagoJson(
        game=f"Manual_{world_data.game['game']}_{world_data.game['creator']}",
        authors=[world_data.game["creator"]],
    )

    files_to_write = {
        "archipelago.json": dataclasses.asdict(ap_json),
        "data/game.json": world_data.game,
        "data/items.json": world_data.items,
        "data/locations.json": world_data.locations,
        "data/options.json": world_data.options,
        "data/songs.json": __load_songs(),
    }

    root = Path(__file__).parent.parent
    src = root / "src"

    for path, data in files_to_write.items():
        with open(src / path, "w") as f:
            json.dump(data, f, indent="\t", ensure_ascii=False)

    game_name = str(ap_json.game)
    world_name = game_name[0].lower() + game_name[1:]

    shutil.rmtree(root / "build", ignore_errors=True)

    with TemporaryDirectory() as apworld_zip_dir:
        shutil.copytree(src, Path(apworld_zip_dir) / world_name)
        apworld_zip = Path(
            shutil.make_archive(
                str(root / "build" / world_name),
                "zip",
                root_dir=apworld_zip_dir,
            )
        )

    apworld = shutil.copy(apworld_zip, apworld_zip.with_name(f"{world_name}.apworld"))

    custom_worlds_dir = root / ".local/Archipelago/custom_worlds"
    os.makedirs(custom_worlds_dir, exist_ok=True)
    shutil.copy(apworld, custom_worlds_dir)


@dataclass
class WorldData:
    game: "GameData"
    items: list["ItemData"]
    locations: list["LocationData"]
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


class ItemData(TypedDict):
    name: str
    category: NotRequired[list[str]]
    progression: NotRequired[bool]
    useful: NotRequired[bool]
    filler: NotRequired[bool]
    count: NotRequired[int]
    value: NotRequired[dict[str, int]]
    # sort-key: NotRequired[str]
    early: NotRequired[bool | int]
    local_early: NotRequired[bool | int]


class LocationData(TypedDict):
    name: str
    requires: NotRequired[str]
    category: NotRequired[list[str]]
    prehint: NotRequired[bool]
    victory: NotRequired[bool]
    place_item: NotRequired[list[str]]
    place_item_category: NotRequired[list[str]]
    dont_place_item: NotRequired[list[str]]
    dont_place_item_category: NotRequired[list[str]]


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


if __name__ == "__main__":
    __main()
