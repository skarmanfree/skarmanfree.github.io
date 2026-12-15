# Skar & Manfree — song pages

One static page per song: cover, an audio player, MP3 and WAV downloads for every
version of the song, and a zip with everything. Plain HTML/CSS/JS, no build step,
served as-is by GitHub Pages; the zip is a GitHub Release asset (ADR-004).

```
assets/            shared CSS, player script, self-hosted Montserrat (OFL)
gianna/            one folder per song: index.html + the files it serves
scripts/           prepare_song.py (files from the masters), upload_release.py (zip),
                   setup-github-token.sh (one-time GitHub access)
docs/              DECISIONS.md (ADRs), ROADMAP.md
dist/              built zips, not committed
index.html         redirects to the latest song
```

## Add a song or a version

1. Put the masters in one folder: a `.wav` and an `.mp3` with the same name for
   each version, and one cover (`.jpg`/`.png`).
2. Build the files (masters are only read). One `--track` per version, in page order:
   ```sh
   python3 -I scripts/prepare_song.py --src "<masters folder>" --slug <slug> \
       --title "<Title>" --artist "<Artists>" --year <yyyy> \
       --track "<Title>" "<master file name without extension>" \
       --track "<Title> (Extended Mix)" "<master file name without extension>"
   ```
   It writes `<slug>/`: the WAVs, the MP3s with ID3 tags (title, artist, album,
   track number, year, cover), `cover.jpg` (1000 px, used for link previews) and
   icons, plus `dist/<slug>.zip`. It prints sizes and durations for the page.
3. Upload the zip to a draft release tagged `<slug>`:
   ```sh
   SSL_CERT_FILE=/etc/ssl/cert.pem python3 -I scripts/upload_release.py \
       --slug <slug> --release-name "<Title>" --asset-name "<Artists-Title>.zip"
   ```
4. Copy `gianna/index.html` to `<slug>/index.html` and change titles, artists,
   file names, sizes, durations, the zip URL and the absolute URLs in the `og:` tags.
5. Point the root `index.html` to the new song if it is the latest.
6. Going live (owner): publish the draft release, then merge the PR.

Keep every committed file under 100 MB (GitHub refuses larger files) and the
whole site under 1 GB.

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
