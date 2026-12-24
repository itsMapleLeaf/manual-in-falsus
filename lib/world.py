from lib.types import EventData
import logging
import dataclasses
from typing import Literal, ClassVar, Unpack, Any
import re
from lib.env import is_release_mode
import json
from lib.paths import root_dir
from collections.abc import Mapping, Sequence, Container, Iterable
from dataclasses import dataclass
from functools import cache

from .types import (
    WorldData,
    GameData,
    StartingItemData,
    range_option,
    ItemData,
    LocationData,
    OptionsData,
    CoreOptionsData,
)


@dataclass
class SongData:
    title: str
    group: str
    item_name: str = dataclasses.field(init=False)
    charts: list["SongChartData"]

    def __post_init__(self):
        self.item_name = re.sub(r"\s*:\s*", " ", self.title).strip()
        self.charts.sort(key=lambda it: it.level)


@dataclass
class SongChartData:
    location_count: ClassVar = 2

    song_title: str
    diff: Literal["min", "evo", "ult", "fbd"]
    level: int
    location_names: list[str] = dataclasses.field(init=False)

    def __post_init__(self):
        self.location_names = [
            f"{self.song_title} [{self.diff.upper()} {self.level}] - {goal}"
            for goal in [
                "Dive Cleared",
                "Interference Clear",
            ]
        ]


@cache
def load_song_db():
    with open(root_dir / "src/data/song_db.json", encoding="utf8") as f:
        song_db = json.load(f)

    return [
        SongData(
            title=song_entry["title"] if "title" in song_entry else song_key,
            group=song_entry["arc"],
            charts=[
                SongChartData(
                    song_title=(
                        song_entry["title"] if "title" in song_entry else song_key
                    ),
                    diff=diff_name,
                    level=diff_entry["level"],
                )
                for (diff_name, diff_entry) in song_entry["difficulties"].items()
            ],
        )
        for (song_key, song_entry) in song_db["songs"].items()
    ]


def create_world_data() -> WorldData:
    songs = load_song_db()
    total_song_count = len(songs)

    songs_category = "(Songs)"

    game = GameData(
        game="InFalsus",
        creator="MapleLeaf",
        filler_item_name="False Remnant",
        starting_items=[],
    )

    if not is_release_mode:
        logging.info("Building in development mode; pass RELEASE=1 for release mode")
        game["game"] += "_dev"

    required_remnant_percentage_option = "required_remnant_percentage"

    user_options = {
        "song_count": range_option(
            "The total number of songs you'll have in your multiworld (including your goal song)",
            range_start=5,
            range_end=total_song_count,
            default=50,
        ),
        "starting_song_count": range_option(
            "The number of songs you'll have unlocked at the start",
            range_start=1,
            range_end=10,
            default=3,
        ),
        required_remnant_percentage_option: range_option(
            "The percentage of remnants required to complete your multiworld",
            range_start=0,
            range_end=100,
            default=40,
        ),
        "min_level": range_option(
            "The minimum level for song difficulties",
            range_start=1,
            range_end=15,
            default=1,
        ),
        "max_level": range_option(
            "The maximum level for song difficulties",
            range_start=1,
            range_end=15,
            default=15,
        ),
    }

    items = list[ItemData]()

    def item(*, sort_key: str | None = None, **args: Unpack[ItemData]):
        data = ItemData(**args)
        if sort_key != None:
            data["sort-key"] = sort_key
        items.append(data)
        return data

    locations = list[LocationData]()

    def location(*, sort_key: str | None = None, **args: Unpack[LocationData]):
        data = LocationData(**args)
        if sort_key != None:
            data["sort-key"] = sort_key
        locations.append(data)
        return data

    events = list[EventData]()

    def event(**args: Unpack[EventData]):
        data = EventData(**args)
        events.append(data)
        return data

    interference_levels = [
        "Extreme (EX+ Rank Required)",
        "Heavy (EX Rank Required)",
        "Medium (AA Rank Required)",
        "Light (A Rank Required)",
        "Minor (B Rank Required)",
        "None (C Rank Required)",
    ]

    lower_interference_item = item(
        name="Lower Interference Level",
        category=["(Interference)"],
        progression=True,
        count=len(interference_levels) * 2,
        early=1,
    )["name"]

    for index, interference_level in enumerate(interference_levels):
        event(
            name=f"{len(interference_levels) - index - 1} - {interference_level}",
            category=["(Interference)"],
            requires=f"|{lower_interference_item}:{index}|",
            visible=True,
        )

    remnant = item(
        name="Remnant",
        category=["(Remnants)"],
        progression_skip_balancing=True,  # so we get these ideally less often than songs
    )

    completed_goal_song = item(
        name="Completed Goal Song",
        progression=True,
    )

    location(
        name="Unlock Goal Song",
        category=["(Goal)"],
        prehint=True,
        requires=requires_all(
            requires_option_percent(
                item_name=remnant["name"],
                option_name=required_remnant_percentage_option,
            ),
            f"|{lower_interference_item}:{len(interference_levels)}|",
        ),
    )

    location(
        name="Completed Goal Song",
        category=["(Goal Completion)"],
        victory=True,
        requires=f"|{completed_goal_song['name']}|",
    )

    for song in songs:
        item(
            name=song.item_name,
            category=[songs_category, song.group],
            progression=True,
            sort_key=song.item_name.lower(),
        )

        song_levels_shortlist = "/".join(str(chart.level) for chart in song.charts)

        for chart in song.charts:
            for location_index, location_name in enumerate(chart.location_names):
                location(
                    name=location_name,
                    category=[
                        songs_category,
                        f"{songs_category} (Level {chart.level})",
                        f"{songs_category} {song.title} [{song_levels_shortlist}]",
                        song.group,
                    ],
                    requires=f"|{song.item_name}|",
                    sort_key=compound_sort_key(
                        song.title.lower(), chart.level, location_index
                    ),
                )

    return WorldData(
        game=game,
        items=items,
        locations=locations,
        events=events,
        options=OptionsData(
            core=CoreOptionsData(),
            user=user_options,
        ),
    )


def compound_sort_key(*values: object):
    return ":".join(str(item) for item in values)


def requires_option_percent(
    item_name: str,
    option_name: str,
):
    return "{OptionCountPercent(%s, %s)}" % (item_name, option_name)


def requires_all(*requirements: str):
    return " and ".join(requirements)
