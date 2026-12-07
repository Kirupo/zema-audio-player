"""Zema Slim: prepare songs for the microSD card.

The DFPlayer plays /MP3/0001.mp3, /MP3/0002.mp3 ... by number and cannot read song titles.
This script copies your songs into that numbered layout and writes playlist.csv
(number,title) for the player's screen. Upload playlist.csv in sync mode (hold PLAY).

Usage:  python make_playlist.py "C:/Music/my songs" "E:/"        (E: = the microSD card)
        python make_playlist.py "C:/Music/my songs" out_folder   (then copy out_folder/MP3 to the card)
Only .mp3 and .wav are copied. Title = "Artist - Title" from the ID3 tag if mutagen is installed
(pip install mutagen), otherwise the file name.
"""
import csv, shutil, sys
from pathlib import Path

def title_of(p: Path) -> str:
    try:
        from mutagen.easyid3 import EasyID3
        t = EasyID3(p)
        artist, name = t.get("artist", [""])[0], t.get("title", [""])[0]
        if name:
            return f"{artist} - {name}" if artist else name
    except Exception:
        pass
    return p.stem.replace("_", " ")

def main(src: str, dst: str) -> None:
    songs = sorted(f for f in Path(src).rglob("*") if f.suffix.lower() in (".mp3", ".wav"))
    if not songs:
        sys.exit("no .mp3 / .wav files found")
    if len(songs) > 3000:
        sys.exit("the DFPlayer MP3 folder holds at most 3000 files")
    out = Path(dst) / "MP3"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, f in enumerate(songs, 1):
        shutil.copy2(f, out / f"{i:04d}{f.suffix.lower()}")
        title = title_of(f).replace(",", " ").replace("\n", " ").strip()[:60]
        rows.append((f"{i:04d}", title))
        print(f"{i:04d}  {title}")
    with open(Path(dst) / "playlist.csv", "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print(f"\n{len(rows)} songs -> {out}\nplaylist.csv -> {Path(dst) / 'playlist.csv'} (upload it in sync mode)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
