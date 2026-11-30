# Skar & Manfree — song pages

One static page per song: cover, an audio player and three downloads
(MP3, WAV, and a zip with WAV + MP3 + cover). Plain HTML/CSS/JS, no build step,
served as-is by GitHub Pages.

```
assets/            shared CSS, player script, self-hosted Montserrat (OFL)
gianna/            one folder per song: index.html + the files it serves
scripts/           prepare_song.py builds a song's files from the masters
docs/              DECISIONS.md (ADRs), ROADMAP.md
index.html         redirects to the latest song
```

## Add a song

1. Put the masters in one folder: one `.wav`, one `.mp3`, one cover (`.jpg`/`.png`).
2. Build the files (masters are only read):
   ```sh
   python3 -I scripts/prepare_song.py --src "<masters folder>" --slug <slug> \
       --title "<Title>" --artist "<Artists>" --year <yyyy>
   ```
   It writes `<slug>/`: the WAV, the MP3 with ID3 tags (title, artist, year,
   cover), the zip, `cover.jpg` (1000 px, used for link previews) and icons.
   It prints the sizes for the button labels.
3. Copy `gianna/index.html` to `<slug>/index.html` and change title, artists,
   file names, sizes, duration and the absolute URLs in the `og:` tags.
4. Point the root `index.html` to the new song if it is the latest.

Keep every file under 100 MB (GitHub refuses larger files) and the whole
site under 1 GB.

## GitHub access

Run `scripts/setup-github-token.sh` once in Terminal (see ADR-003): it stores the
organisation token in the Keychain and makes this repository use it.

## Preview locally

```sh
python3 -m http.server 8765 --bind 127.0.0.1
# open http://127.0.0.1:8765/gianna/
```

Python's server ignores HTTP Range requests, so seeking in the player may jump
back to the start locally; GitHub Pages supports Range.
