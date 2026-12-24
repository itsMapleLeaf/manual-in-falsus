from lib.types import ArchipelagoJson
from lib.world import create_world_data, load_song_db
import logging
import dataclasses
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory


def __main():
    world_data = create_world_data()

    ap_json = ArchipelagoJson(
        game=f"Manual_{world_data.game['game']}_{world_data.game['creator']}",
        authors=[world_data.game["creator"]],
        minimum_ap_version="0.6.7",
    )

    files_to_write: dict = {
        "archipelago.json": {
            k: v for k, v in dataclasses.asdict(ap_json).items() if v != None
        },
        "data/game.json": world_data.game,
        "data/items.json": world_data.items,
        "data/events.json": world_data.events,
        "data/locations.json": world_data.locations,
        "data/options.json": world_data.options,
        "data/song_info.json": {
            song.title: dataclasses.asdict(song) for song in load_song_db()
        },
    }

    root = Path(__file__).parent.parent
    src = root / "src"

    for path, data in files_to_write.items():
        with open(src / path, "w", encoding="utf8") as f:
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
    logging.info(f"Built to {apworld}")

    user_copy = shutil.copy(apworld, Path("C:/ProgramData/Archipelago/custom_worlds"))
    logging.info(f"Copied to {user_copy}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    __main()
