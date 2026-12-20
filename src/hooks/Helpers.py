from typing import Optional, Any
from BaseClasses import MultiWorld
from .State import disabled_items_by_player, disabled_locations_by_player

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the category, False to disable it, or None to use the default behavior
def before_is_category_enabled(multiworld: MultiWorld, player: int, category_name: str) -> Optional[bool]:
    if getattr(multiworld, "generation_is_fake", False):
        return None

    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the item, False to disable it, or None to use the default behavior
def before_is_item_enabled(multiworld: MultiWorld, player: int, item:  dict[str, Any]) -> Optional[bool]:
    if getattr(multiworld, "generation_is_fake", False):
        return None

    if item["name"] in disabled_items_by_player[player]:
        return False


# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the location, False to disable it, or None to use the default behavior
def before_is_location_enabled(
    multiworld: MultiWorld, player: int, location: dict[str, Any]
) -> Optional[bool]:
    if getattr(multiworld, "generation_is_fake", False):
        return None

    if location["name"] in disabled_locations_by_player[player]:
        return False


# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the event, False to disable it, or None to use the default behavior
def before_is_event_enabled(multiworld: MultiWorld, player: int, event:  dict[str, Any]) -> Optional[bool]:
    if getattr(multiworld, "generation_is_fake", False):
        return None

    return None
