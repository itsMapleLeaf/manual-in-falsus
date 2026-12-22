from lib.env import is_release_mode
import os
from functools import cache

from lib.types import (
    WorldData,
    GameData,
    StartingItemData,
    range_option,
    ItemData,
    LocationData,
    OptionsData,
    CoreOptionsData,
)


@cache
def load_songs():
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


def generate_world_data() -> "WorldData":
    songs_by_category = load_songs()

    total_song_count = len(
        [song for song_list in songs_by_category.values() for song in song_list]
    )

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

    for category, songs in load_songs().items():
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
