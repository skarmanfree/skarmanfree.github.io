#!/usr/bin/env python3
"""Build the downloadable files of one song page (one or more versions).

Reads the masters under --src: for every --track, <STEM>.wav and <STEM>.mp3
(searched recursively), plus the only cover image in the folder. Writes:

  <slug>/<file>.wav    copy of each WAV master
  <slug>/<file>.mp3    each MP3 with ID3v2.3 tags (title, artist, album, track, year, cover)
  <slug>/cover.jpg     1000 px cover for the page and link previews
  <slug>/icon-180.png  touch icon
  <slug>/icon-64.png   favicon
  dist/<slug>.zip      "download all": every WAV and MP3 plus the full-size cover,
                       uploaded as a release asset by upload_release.py (ADR-004)

<file> is the slug of "<artist> <track title>". The masters are only read.
Needs macOS `sips` and `afinfo`.

Usage:
  python3 -I scripts/prepare_song.py --src "<folder>" --slug gianna --title "Gianna" \\
      --artist "Skar & Manfree, Maury J" --year 2026 \\
      --track "Gianna" "Skar & Manfree, Maury J - Gianna" \\
      --track "Gianna (Extended Mix)" "Skar & Manfree - Gianna (Extended Mix)"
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


def find_files(src: pathlib.Path, suffixes: tuple[str, ...], stem: str | None = None) -> list[pathlib.Path]:
    return sorted(
        p for p in src.rglob("*")
        if p.is_file() and p.suffix.lower() in suffixes and not p.name.startswith(".")
        and (stem is None or p.stem == stem)
    )


def find_one(src: pathlib.Path, suffixes: tuple[str, ...], stem: str | None = None) -> pathlib.Path:
    hits = find_files(src, suffixes, stem)
    if len(hits) != 1:
        what = f"{stem}{'/'.join(suffixes)}" if stem else "/".join(suffixes)
        sys.exit(f"expected exactly one {what} under {src}, found {len(hits)}")
    return hits[0]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", " ")).strip("-")


def sips(src: pathlib.Path, dst: pathlib.Path, size: int, fmt: str, quality: int | None = None) -> None:
    cmd = ["sips", "-Z", str(size), "-s", "format", fmt]
    if quality is not None:
        cmd += ["-s", "formatOptions", str(quality)]
    subprocess.run(cmd + [str(src), "--out", str(dst)], check=True, capture_output=True)


def duration(path: pathlib.Path) -> float:
    out = subprocess.run(["afinfo", str(path)], check=True, capture_output=True, text=True).stdout
    return float(re.search(r"estimated duration: ([\d.]+)", out).group(1))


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


def tag_mp3(src: pathlib.Path, dst: pathlib.Path, tags: dict[str, str], cover_jpeg: bytes) -> None:
    frames = b"".join(_text_frame(fid, value) for fid, value in tags.items())
    # APIC: Latin-1 description, MIME type, picture type 3 (front cover), empty description
    frames += _frame("APIC", b"\x00" + b"image/jpeg\x00" + b"\x03" + b"\x00" + cover_jpeg)
    header = b"ID3\x03\x00\x00" + _syncsafe(len(frames))
    dst.write_bytes(header + frames + _strip_id3v2(src.read_bytes()))


# --- main --------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=pathlib.Path)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True, help="release title, used for the zip and the album tag")
    ap.add_argument("--artist", required=True)
    ap.add_argument("--year", required=True)
    ap.add_argument("--track", required=True, nargs=2, action="append", metavar=("TITLE", "MASTER_STEM"),
                    help="one per version, in page order; MASTER_STEM is the master file name without extension")
    args = ap.parse_args()

    cover = find_one(args.src, (".jpg", ".jpeg", ".png"))
    out = REPO / args.slug
    out.mkdir(exist_ok=True)
    dist = REPO / "dist"
    dist.mkdir(exist_ok=True)

    sips(cover, out / "cover.jpg", 1000, "jpeg", 82)
    sips(cover, out / "icon-180.png", 180, "png")
    sips(cover, out / "icon-64.png", 64, "png")
    cover_web = (out / "cover.jpg").read_bytes()

    release = f"{args.artist} - {args.title}"
    built = []  # (title, served file stem, readable name)
    for number, (title, master_stem) in enumerate(args.track, start=1):
        wav = find_one(args.src, (".wav",), master_stem)
        mp3 = find_one(args.src, (".mp3",), master_stem)
        stem = slugify(f"{args.artist} {title}")
        shutil.copyfile(wav, out / f"{stem}.wav")
        tag_mp3(mp3, out / f"{stem}.mp3", {
            "TIT2": title, "TPE1": args.artist, "TALB": args.title,
            "TRCK": f"{number}/{len(args.track)}", "TYER": args.year,
        }, cover_web)
        built.append((title, stem, f"{args.artist} - {title}"))

    zip_path = dist / f"{args.slug}.zip"
    with tempfile.TemporaryDirectory() as tmp:
        full_cover = pathlib.Path(tmp) / "cover.jpg"
        if cover.suffix.lower() in (".jpg", ".jpeg"):
            shutil.copyfile(cover, full_cover)
        else:
            sips(cover, full_cover, 4096, "jpeg", 92)
        with zipfile.ZipFile(zip_path, "w") as z:
            for _, stem, nice in built:
                z.write(out / f"{stem}.wav", f"{release}/{nice}.wav", zipfile.ZIP_DEFLATED, 9)
                z.write(out / f"{stem}.mp3", f"{release}/{nice}.mp3", zipfile.ZIP_STORED)
            z.write(full_cover, f"{release}/{release} (Cover).jpg", zipfile.ZIP_STORED)

    mb = lambda p: f"{p.stat().st_size / 1e6:.1f} MB".replace(".", ",")
    for title, stem, nice in built:
        exact = duration(out / f"{stem}.mp3")
        secs = int(exact)  # truncated, like the player's clock
        print(f"{title}  ({secs // 60}:{secs % 60:02d}, data-duration {exact:.2f})")
        print(f"  {stem}.mp3  {mb(out / f'{stem}.mp3')}  -> download as \"{nice}.mp3\"")
        print(f"  {stem}.wav  {mb(out / f'{stem}.wav')}  -> download as \"{nice}.wav\"")
    print(f"zip  {zip_path.relative_to(REPO)}  {mb(zip_path)}  (folder \"{release}\")")


if __name__ == "__main__":
    main()
