from typing import TypedDict, Literal


class Song(TypedDict):
    title: str
    group: str
    item_name: str
    charts: list["Chart"]


class Chart(TypedDict):
    song_title: str
    diff: Literal["min", "evo", "ult", "fbd"]
    level: int
    location_names: list[str]


chart_pools_by_player = dict[int, list[Chart]]()
goal_charts_by_player = dict[int, Chart]()

disabled_items_by_player = dict[int, set[str]]()
disabled_locations_by_player = dict[int, set[str]]()
