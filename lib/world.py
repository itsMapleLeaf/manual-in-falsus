import logging
import dataclasses
from typing import Literal, ClassVar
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
            f"{self.song_title} ({self.diff.upper()} {self.level}) - {number}"
            for number in range(1, SongChartData.location_count + 1)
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
        starting_items=[
            StartingItemData(
                item_categories=[songs_category],
                random=1,
            )
        ],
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
    locations = list[LocationData]()

    remnant = ItemData(
        name="Remnant",
        category=["(Remnants)"],
        progression_skip_balancing=True,  # so we get these ideally less often than songs
    )
    items.append(remnant)

    completed_goal_song = ItemData(
        name="Completed Goal Song",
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
            prehint=True,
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

    for song in songs:
        item = ItemData(
            name=song.item_name,
            category=[songs_category, song.group],
            progression=True,
            **{"sort-key": song.item_name.lower()},
        )
        items.append(item)

        for chart in song.charts:
            for location_index, location_name in enumerate(chart.location_names):
                locations.append(
                    LocationData(
                        name=location_name,
                        category=[songs_category, song.group],
                        requires=f"|{song.item_name}|",
                        **{
                            "sort-key": ":".join(
                                map(
                                    str,
                                    [song.title.lower(), chart.level, location_index],
                                )
                            )
                        },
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
