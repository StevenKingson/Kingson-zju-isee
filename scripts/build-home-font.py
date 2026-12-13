"""Make a small, locally served OFL font for the home screen. Run with fontTools installed."""
import argparse
import json
from pathlib import Path
from shutil import copyfile
from fontTools import subset
from fontTools.ttLib import TTFont

docs = Path(__file__).resolve().parents[1] / "docs"

def build(source, license_file):
    font = TTFont(source, recalcTimestamp=False)
    # Keep the UI, status messages, CJK song titles, and basic Latin.
    text = "".join((docs / filename).read_text(encoding="utf-8") for filename in [
        "index.md", "javascripts/homepage.js", "javascripts/widgets.js",
    ])
    albums = json.loads((docs / "assets/music/playlist.json").read_text(encoding="utf-8-sig"))
    for album in albums["playlists"]:
        text += album["title"]
        for item in album["tracks"]:
            text += item["title"] + item.get("artist", "")
    text += "搜索键入以开始搜索结果个符合条件的沒有…，。？《》「」“”"
    options = subset.Options()
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.hinting = False
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=set(map(ord, text)).union(range(32, 127)))
    subsetter.subset(font)

    # Use a new family name for this subset. Preserve the source credits and license.
    names = {1: "Tea Room Round", 2: "Regular", 3: "3.000;TeaRoomRound-Regular",
             4: "Tea Room Round Regular", 6: "TeaRoomRound-Regular",
             16: "Tea Room Round", 17: "Regular"}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID].encode(record.getEncoding())
    font.flavor = "woff"
    target = docs / "assets/home"
    font.save(target / "tea-room-round.woff")
    copyfile(license_file, target / "tea-room-round-OFL.txt")
    print(len(font.getBestCmap()), "characters in the homepage subset")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path, help="ChillRoundF v3.0.ttf")
    parser.add_argument("license", type=Path, help="ChillRound LICENSE")
    args = parser.parse_args()
    build(args.font, args.license)
