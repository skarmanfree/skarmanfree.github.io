#!/usr/bin/env python3
"""Build the downloadable files of one song page.

Reads the masters (one .wav, one .mp3 and one cover image anywhere under --src)
and writes into <repo>/<slug>/:

  <stem>.wav     copy of the WAV master
  <stem>.mp3     the MP3 with ID3v2.3 tags (title, artist, year, cover)
  <stem>.zip     "download all": WAV + tagged MP3 + full-size cover
  cover.jpg      1000 px cover for the page and link previews
  icon-180.png   touch icon
  icon-64.png    favicon

The masters are only read, never modified. Needs macOS `sips`.

Usage:
  python3 -I scripts/prepare_song.py --src "<folder>" --slug gianna \
      --title "Gianna" --artist "Skar & Manfree, Maury J" --year 2026
"""

import argparse
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent


def find_one(src: pathlib.Path, suffixes: tuple[str, ...]) -> pathlib.Path:
    hits = sorted(
        p for p in src.rglob("*")
        if p.is_file() and p.suffix.lower() in suffixes and not p.name.startswith(".")
    )
    if len(hits) != 1:
        sys.exit(f"expected exactly one {'/'.join(suffixes)} file under {src}, found {len(hits)}")
    return hits[0]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", " ")).strip("-")


def sips(src: pathlib.Path, dst: pathlib.Path, size: int, fmt: str, quality: int | None = None) -> None:
    cmd = ["sips", "-Z", str(size), "-s", "format", fmt]
    if quality is not None:
        cmd += ["-s", "formatOptions", str(quality)]
    subprocess.run(cmd + [str(src), "--out", str(dst)], check=True, capture_output=True)


# --- ID3v2.3 -----------------------------------------------------------------

def _syncsafe(n: int) -> bytes:
    return bytes([(n >> 21) & 0x7F, (n >> 14) & 0x7F, (n >> 7) & 0x7F, n & 0x7F])


def _frame(frame_id: str, payload: bytes) -> bytes:
    return frame_id.encode("ascii") + struct.pack(">I", len(payload)) + b"\x00\x00" + payload


def _text_frame(frame_id: str, text: str) -> bytes:
    return _frame(frame_id, b"\x01" + text.encode("utf-16"))  # 1 = UTF-16 with BOM


def _strip_id3v2(data: bytes) -> bytes:
    if data[:3] != b"ID3":
        return data
    size = (data[6] << 21) | (data[7] << 14) | (data[8] << 7) | data[9]
    footer = 10 if data[5] & 0x10 else 0
    return data[10 + size + footer:]


def tag_mp3(src: pathlib.Path, dst: pathlib.Path, title: str, artist: str, year: str, cover_jpeg: bytes) -> None:
    frames = (
        _text_frame("TIT2", title)
        + _text_frame("TPE1", artist)
        + _text_frame("TYER", year)
        # APIC: Latin-1 description, MIME type, picture type 3 (front cover), empty description
        + _frame("APIC", b"\x00" + b"image/jpeg\x00" + b"\x03" + b"\x00" + cover_jpeg)
    )
    header = b"ID3\x03\x00\x00" + _syncsafe(len(frames))
    dst.write_bytes(header + frames + _strip_id3v2(src.read_bytes()))


# --- main --------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=pathlib.Path)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--artist", required=True)
    ap.add_argument("--year", required=True)
    args = ap.parse_args()

    wav = find_one(args.src, (".wav",))
    mp3 = find_one(args.src, (".mp3",))
    cover = find_one(args.src, (".jpg", ".jpeg", ".png"))

    out = REPO / args.slug
    out.mkdir(exist_ok=True)
    stem = slugify(f"{args.artist} {args.title}")
    nice = f"{args.artist} - {args.title}"

    sips(cover, out / "cover.jpg", 1000, "jpeg", 82)
    sips(cover, out / "icon-180.png", 180, "png")
    sips(cover, out / "icon-64.png", 64, "png")

    shutil.copyfile(wav, out / f"{stem}.wav")
    tag_mp3(mp3, out / f"{stem}.mp3", args.title, args.artist, args.year, (out / "cover.jpg").read_bytes())

    with tempfile.TemporaryDirectory() as tmp:
        full_cover = pathlib.Path(tmp) / "cover.jpg"
        if cover.suffix.lower() in (".jpg", ".jpeg"):
            shutil.copyfile(cover, full_cover)
        else:
            sips(cover, full_cover, 4096, "jpeg", 92)
        zip_path = out / f"{stem}.zip"
        with zipfile.ZipFile(zip_path, "w") as z:
            z.write(out / f"{stem}.wav", f"{nice}/{nice}.wav", zipfile.ZIP_DEFLATED, 9)
            z.write(out / f"{stem}.mp3", f"{nice}/{nice}.mp3", zipfile.ZIP_STORED)
            z.write(full_cover, f"{nice}/{nice} (Cover).jpg", zipfile.ZIP_STORED)

    for p in sorted(out.iterdir()):
        if p.suffix in (".wav", ".mp3", ".zip", ".jpg", ".png"):
            print(f"{p.stat().st_size / 1e6:8.1f} MB  {p.relative_to(REPO)}")
    print(f"\ndownload names: {nice}.wav / .mp3 / .zip")


if __name__ == "__main__":
    main()
