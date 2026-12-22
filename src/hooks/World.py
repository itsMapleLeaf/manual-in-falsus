# Object classes from AP core, to represent an entire MultiWorld and this individual World that's part of it
from itertools import chain
from typing import Any, cast
from worlds.AutoWorld import World
from BaseClasses import MultiWorld, CollectionState, Item

# Object classes from Manual -- extending AP core -- representing items and locations that are used in generation
from ..Items import ManualItem
from ..Locations import ManualLocation

# Raw JSON data from the Manual apworld, respectively:
#          data/game.json, data/items.json, data/locations.json, data/regions.json
#
from ..Data import game_table, item_table, location_table, region_table

# These helper methods allow you to determine if an option has been set, or what its value is, for any player in the multiworld
from ..Helpers import (
    is_option_enabled,
    get_option_value,
    format_state_prog_items_key,
    ProgItemsCat,
    remove_specific_item,
    load_data_file,
)

# calling logging.info("message") anywhere below in this file will output the message to both console and log file
import logging
import math
import re

# Local world state
from .State import (
    song_pools_by_player,
    disabled_items_by_player,
    disabled_locations_by_player,
    goal_songs_by_player,
)

########################################################################################
## Order of method calls when the world generates:
##    1. create_regions - Creates regions and locations
##    2. create_items - Creates the item pool
##    3. set_rules - Creates rules for accessing regions and locations
##    4. generate_basic - Runs any post item pool options, like place item/category
##    5. pre_fill - Creates the victory location
##
## The create_item method is used by plando and start_inventory settings to create an item from an item name.
## The fill_slot_data method will be used to send data to the Manual client for later use, like deathlink.
########################################################################################


def resolve_set_option_value(
    multiworld: MultiWorld, player: int, name: str
) -> set[str]:
    value = get_option_value(multiworld, player, name)
    if isinstance(value, list):
        value = set(value)
    assert isinstance(
        value, set
    ), f'Fatal: expected option "{name}" to be a set, was "{type(value)}"\nOption value: {value}'
    return value


# Use this function to change the valid filler items to be created to replace item links or starting items.
# Default value is the `filler_item_name` from game.json
def hook_get_filler_item_name(
    world: World, multiworld: MultiWorld, player: int
) -> list[str] | str | bool:
    return False


def before_generate_early(world: World, multiworld: MultiWorld, player: int) -> None:
    """
    This is the earliest hook called during generation, before anything else is done.
    Use it to check or modify incompatible options, or to set up variables for later use.
    """


def before_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called before regions and locations are created. Not clear why you'd want this, but it's here.
    Victory location is included, but Victory event is not placed yet.
    """

    include_songs = resolve_set_option_value(multiworld, player, "include_songs")
    exclude_songs = resolve_set_option_value(multiworld, player, "exclude_songs")
    total_song_count: int = get_option_value(multiworld, player, "song_count")

    logging.debug(
        f"Player {player}:\n\t{include_songs=}\n\t{exclude_songs=}\n\t{total_song_count=}"
    )

    song_data = load_data_file("songs.json")
    song_names = set(
        str(entry["title"] if "title" in entry else key)
        for (key, entry) in song_data["songs"].items()
    )

    player_songs = set(include_songs)

    if len(player_songs) < total_song_count:
        remaining_song_count = total_song_count - len(player_songs)
        logging.debug(
            f"Player {player}: including {remaining_song_count} additional songs"
        )
        player_songs.update(
            multiworld.random.sample(
                list(song_names - player_songs - exclude_songs),
                k=remaining_song_count,
            )
        )

    song_pools_by_player[player] = set(player_songs)
    logging.debug(f"Player {player} song pool: {song_pools_by_player[player]}")

    disabled_items_by_player[player] = set(
        re.sub(r"\s*:\s*", " ", song) for song in song_names if song not in player_songs
    )

    disabled_locations_by_player[player] = set(
        location
        for song in song_names
        if song not in player_songs
        for location in (f"{song} - 1", f"{song} - 2")
    )


def after_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called after regions and locations are created, in case you want to see or modify that information.
    Victory location is included.

    Use this hook to modify locations from the world
    If you wish to remove them entirely, use Helpers.before_is_location_enabled instead.
    """

    # Add your code here to calculate which locations to exclude
    for region in multiworld.regions:
        if region.player == player:
            for location in region.locations:
                # If you have other things you want to modify, you can do it here as well.
                # The fields you might care about are: item_rule, always_allow, progress_type, and show_in_spoiler.
                pass

# This hook allows you to access the item names & counts before the items are created. Use this to increase/decrease the amount of a specific item in the pool
# Valid item_config key/values:
# {"Item Name": 5} <- This will create qty 5 items using all the default settings
# {"Item Name": {"useful": 7}} <- This will create qty 7 items and force them to be classified as useful
# {"Item Name": {"progression": 2, "useful": 1}} <- This will create 3 items, with 2 classified as progression and 1 as useful
# {"Item Name": {0b0110: 5}} <- If you know the special flag for the item classes, you can also define non-standard options. This setup
#       will create 5 items that are the "useful trap" class
# {"Item Name": {ItemClassification.useful: 5}} <- You can also use the classification directly
def before_create_items_all(item_config: dict[str, int|dict], world: World, multiworld: MultiWorld, player: int) -> dict[str, int|dict]:
    song_count = len(song_pools_by_player[player])
    item_config["Remnant"] = song_count
    return item_config

# The item pool before place_item(_category) are processed, in case you want to see the raw item pool at that stage
def before_create_items_place_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# The item pool before starting items are processed, in case you want to see the raw item pool at that stage
def before_create_items_starting(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:

    def get_location_by_name(name: str):
        locations = multiworld.get_unfilled_locations(player=player)
        for l in locations:
            if l.name == name:
                return l

        list_text = "\n".join(f"- {l.name}" for l in locations)
        raise Exception(
            f'Failed to find location by name "{name}"; Locations:\n{list_text}'
        )

    def get_item_by_name(name: str):
        for i in item_pool:
            if i.name == name:
                return i

        list_text = "\n".join(f"- {item.name}" for item in item_pool)
        raise Exception(
            f'Failed to find unplaced item by name "{name}"; Item pool:\n{list_text}'
        )

    def place_item_at_location(item_name: str, location_name: str):
        location = get_location_by_name(location_name)
        item = get_item_by_name(item_name)
        location.place_locked_item(item)
        remove_specific_item(item_pool, item)

    goal_song_choices = resolve_set_option_value(multiworld, player, "goal_songs")

    if goal_song_choices == set():
        goal_song_choices = set(song_pools_by_player[player])
        logging.debug(
            f"Player {player}: No goal song choices given, using entire song pool"
        )
    else:
        goal_song_choices.intersection_update(song_pools_by_player[player])
        logging.debug(f"Player {player}: {goal_song_choices=}")

    goal_song = multiworld.random.choice(list(goal_song_choices))
    goal_songs_by_player[player] = goal_song
    logging.debug(f"Player {player}: {goal_song=}")

    place_item_at_location(re.sub(r"\s*:\s*", " ", goal_song), "Unlock Goal Song")
    place_item_at_location("Completed Goal Song", f"{goal_song} - 1")
    place_item_at_location("Completed Goal Song", f"{goal_song} - 2")

    world.options.start_location_hints.value.update(
        {
            f"{goal_song} - 1",
            f"{goal_song} - 2",
        }
    )

    return item_pool


# The item pool after starting items are processed but before filler is added, in case you want to see the raw item pool at that stage
def before_create_items_filler(
    item_pool: list[Item], world: World, multiworld: MultiWorld, player: int
) -> list:
    # Use this hook to remove items from the item pool
    # itemNamesToRemove: list[str] = [] # List of item names

    # Add your code here to calculate which items to remove.
    #
    # Because multiple copies of an item can exist, you need to add an item name
    # to the list multiple times if you want to remove multiple copies of it.

    # for itemName in itemNamesToRemove:
    #     item = next(i for i in item_pool if i.name == itemName)
    #     remove_specific_item(item_pool, item)

    # Some other useful hook options:

    ## Place an item at a specific location
    # location = next(l for l in multiworld.get_unfilled_locations(player=player) if l.name == "Location Name")
    # item_to_place = next(i for i in item_pool if i.name == "Item Name")
    # location.place_locked_item(item_to_place)
    # remove_specific_item(item_pool, item_to_place)

    # for loc in multiworld.get_filled_locations(player):
    #     loc.item

    return item_pool


# The complete item pool prior to being set for generation is provided here, in case you want to make changes to it
def after_create_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# Called before rules for accessing regions and locations are created. Not clear why you'd want this, but it's here.
def before_set_rules(world: World, multiworld: MultiWorld, player: int):
    pass

# Called after rules for accessing regions and locations are created, in case you want to see or modify that information.
def after_set_rules(world: World, multiworld: MultiWorld, player: int):
    # Use this hook to modify the access rules for a given location

    def Example_Rule(state: CollectionState) -> bool:
        # Calculated rules take a CollectionState object and return a boolean
        # True if the player can access the location
        # CollectionState is defined in BaseClasses
        return True

    ## Common functions:
    # location = world.get_location(location_name, player)
    # location.access_rule = Example_Rule

    ## Combine rules:
    # old_rule = location.access_rule
    # location.access_rule = lambda state: old_rule(state) and Example_Rule(state)
    # OR
    # location.access_rule = lambda state: old_rule(state) or Example_Rule(state)

# The item name to create is provided before the item is created, in case you want to make changes to it
def before_create_item(item_name: str, world: World, multiworld: MultiWorld, player: int) -> str:
    return item_name

# The item that was created is provided after creation, in case you want to modify the item
def after_create_item(item: ManualItem, world: World, multiworld: MultiWorld, player: int) -> ManualItem:
    return item

# This method is run towards the end of pre-generation, before the place_item options have been handled and before AP generation occurs
def before_generate_basic(world: World, multiworld: MultiWorld, player: int):
    pass

# This method is run every time an item is added to the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be cancelled/undone in after_remove_item
def after_collect_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you add to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] += 1
    pass

# This method is run every time an item is removed from the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be first done in after_collect_item
def after_remove_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you undo the addition to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] -= 1
    pass


# This is called before slot data is set and provides an empty dict ({}), in case you want to modify it before Manual does
def before_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called after slot data is set and provides the slot data at the time, in case you want to check and modify it after Manual is done with it
def after_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called right at the end, in case you want to write stuff to the spoiler log
def before_write_spoiler(world: World, multiworld: MultiWorld, spoiler_handle) -> None:
    pass

# This is called when you want to add information to the hint text
def before_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:

    ### Example way to use this hook:
    # if player not in hint_data:
    #     hint_data.update({player: {}})
    # for location in multiworld.get_locations(player):
    #     if not location.address:
    #         continue
    #
    #     use this section to calculate the hint string
    #
    #     hint_data[player][location.address] = hint_string

    pass


def after_extend_hint_information(
    hint_data: dict[int, dict[int, str]],
    world: World,
    multiworld: MultiWorld,
    player: int,
) -> None:
    total: int = world.get_item_counts(player, only_progression=True)["Remnant"]
    percentage: int = get_option_value(
        multiworld, player, "required_remnant_percentage"
    )
    required = math.ceil(total * (percentage / 100.0))

    location = multiworld.get_location("Unlock Goal Song", player)
    assert location.address != None
    player_hint_data = hint_data.setdefault(player, {})
    player_hint_data[location.address] = f"Remnants required: {required}"


def hook_interpret_slot_data(world: World, player: int, slot_data: dict[str, Any]) -> dict[str, Any]:
    """
        Called when Universal Tracker wants to perform a fake generation
        Use this if you want to use or modify the slot_data for passed into re_gen_passthrough
    """
    return slot_data
