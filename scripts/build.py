import dataclasses
from functools import cache
import os
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
from .__world import generate_world_data, load_songs
from .__types import ArchipelagoJson

def __main():
    world_data = generate_world_data()

    ap_json = ArchipelagoJson(
        game=f"Manual_{world_data.game['game']}_{world_data.game['creator']}",
        authors=[world_data.game["creator"]],
    )

    files_to_write: dict = {
        "archipelago.json": dataclasses.asdict(ap_json),
        "data/game.json": world_data.game,
        "data/items.json": world_data.items,
        "data/locations.json": world_data.locations,
        "data/options.json": world_data.options,
        "data/songs.json": load_songs(),
    }

    root = Path(__file__).parent.parent
    src = root / "src"

    for path, data in files_to_write.items():
        with open(src / path, "w") as f:
            json.dump(data, f, indent="\t", ensure_ascii=False)

    game_name = ap_json.game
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

    shutil.copy(apworld, "C:/ProgramData/Archipelago/custom_worlds")


if __name__ == "__main__":
    __main()
