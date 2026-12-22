import re
from lib.env import is_release_mode
import json
from lib.paths import root_dir
from collections.abc import Mapping, Sequence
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
    levels: Mapping[str, int]


@cache
def load_songs() -> Sequence[SongData]:
    with open(root_dir / "src/data/songs.json", encoding="utf8") as f:
        data = json.load(f)

    return [
        SongData(
            title=entry["title"] if "title" in entry else key,
            group=entry["arc"],
            levels={
                key: entry["level"] for (key, entry) in entry["difficulties"].items()
            },
        )
        for (key, entry) in data["songs"].items()
    ]


def generate_world_data() -> WorldData:
    songs = load_songs()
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

    if is_release_mode:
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
            name=re.sub(r"\s*:\s*", " ", song.title),
            category=[songs_category, song.group],
            progression=True,
        )
        items.append(item)

        for i in range(2):
            locations.append(
                LocationData(
                    name=f"{song.title} - {i + 1}",
                    category=[songs_category, song.group],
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
