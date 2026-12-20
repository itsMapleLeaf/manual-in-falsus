import array
from dataclasses import dataclass
import dataclasses
from functools import cache
from numbers import Number
import os
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
from typing import Mapping, NotRequired, Sequence, TypedDict
from zipfile import ZipFile


@dataclass
class WorldData:
    game: "GameData"
    items: list["ItemData"]
    locations: list["LocationData"]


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


def __generate_world_data() -> WorldData:

    items = list[ItemData]()
    locations = list[LocationData]()

    remnant = ItemData(
        name="Remnant",
        category=["Remnants"],
        count=30,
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
            # place_item_category=["Songs"],
            requires=f"|{remnant['name']}:50%|",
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

    songs_category = "Songs"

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

    game = GameData(
        game="InFalsus",
        creator="MapleLeaf",
        starting_items=[
            StartingItemData(
                item_categories=[songs_category],
                random=1,
            )
        ],
    )

    return WorldData(
        game=game,
        items=items,
        locations=locations,
    )


type JsonPrimitive = str | bool | int | float | None
type JsonStructure = JsonPrimitive | Sequence[JsonValue] | Mapping[str, JsonValue]
type JsonValue = JsonPrimitive | JsonStructure


def __main():
    world_data = __generate_world_data()

    ap_json = ArchipelagoJson(
        game=f"Manual_{world_data.game['game']}_{world_data.game['creator']}",
        authors=[world_data.game["creator"]],
    )

    files_to_write = {
        "data/items.json": world_data.items,
        "data/locations.json": world_data.locations,
        "data/game.json": world_data.game,
        "data/songs.json": __load_songs(),
        "archipelago.json": dataclasses.asdict(ap_json),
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


if __name__ == "__main__":
    __main()
