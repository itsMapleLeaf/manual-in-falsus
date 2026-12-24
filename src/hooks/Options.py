# Object classes from AP that represent different types of options that you can create
import logging
from Options import (
    Option,
    FreeText,
    NumericOption,
    Toggle,
    DefaultOnToggle,
    Choice,
    TextChoice,
    Range,
    NamedRange,
    OptionGroup,
    PerGameCommonOptions,
    ItemSet,
    OptionSet,
)

# These helper methods allow you to determine if an option has been set, or what its value is, for any player in the multiworld
from ..Helpers import is_option_enabled, get_option_value, load_data_file
from typing import Type, Any


####################################################################
# NOTE: At the time that options are created, Manual has no concept of the multiworld or its own world.
#       Options are defined before the world is even created.
#
# Example of creating your own option:
#
#   class MakeThePlayerOP(Toggle):
#       """Should the player be overpowered? Probably not, but you can choose for this to do... something!"""
#       display_name = "Make me OP"
#
#   options["make_op"] = MakeThePlayerOP
#
#
# Then, to see if the option is set, you can call is_option_enabled or get_option_value.
#####################################################################


# To add an option, use the before_options_defined hook below and something like this:
#   options["total_characters_to_win_with"] = TotalCharactersToWinWith
#
# class TotalCharactersToWinWith(Range):
#     """Instead of having to beat the game with all characters, you can limit locations to a subset of character victory locations."""
#     display_name = "Number of characters to beat the game with before victory"
#     range_start = 10
#     range_end = 50
#     default = 50

song_map: dict[str, dict[str, Any]] = load_data_file("song_info.json")


class IncludeSongs(OptionSet):
    """Forces these songs to be included in the multiworld"""
    valid_keys = set(song_map.keys())


class ExcludeSongs(OptionSet):
    """Forces these songs to be excluded from the multiworld"""
    valid_keys = set(song_map.keys())


class GoalSongs(OptionSet):
    """Ensures the goal song will be chosen from the provided songs. Otherwise, it'll pick a goal song from the entire pool"""
    valid_keys = set(song_map.keys())


# This is called before any manual options are defined, in case you want to define your own with a clean slate or let Manual define over them
def before_options_defined(options: dict[str, Type[Option[Any]]]) -> dict[str, Type[Option[Any]]]:
    options["include_songs"] = IncludeSongs
    options["exclude_songs"] = ExcludeSongs
    options["goal_songs"] = GoalSongs

    return options

# This is called after any manual options are defined, in case you want to see what options are defined or want to modify the defined options
def after_options_defined(options: Type[PerGameCommonOptions]):
    # To access a modifiable version of options check the dict in options.type_hints
    # For example if you want to change DLC_enabled's display name you would do:
    # options.type_hints["DLC_enabled"].display_name = "New Display Name"

    #  Here's an example on how to add your aliases to the generated goal
    # options.type_hints['goal'].aliases.update({"example": 0, "second_alias": 1})
    # options.type_hints['goal'].options.update({"example": 0, "second_alias": 1})  #for an alias to be valid it must also be in options

    pass

# Use this Hook if you want to add your Option to an Option group (existing or not)
def before_option_groups_created(groups: dict[str, list[Type[Option[Any]]]]) -> dict[str, list[Type[Option[Any]]]]:
    # Uses the format groups['GroupName'] = [TotalCharactersToWinWith]
    return groups

def after_option_groups_created(groups: list[OptionGroup]) -> list[OptionGroup]:
    return groups
