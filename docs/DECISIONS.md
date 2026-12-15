# Decision log (ADR)

Every decision that cannot be read from the code lives here.
Format: number, date, status, context, decision, consequences.
An accepted decision is never edited: a new ADR supersedes or amends it and cites it.

Statuses: `accepted` · `amended by ADR-xxx` · `superseded by ADR-xxx` · `proposed`

---

## ADR-001 · Static page per song, files built ahead

Date: 2026-11-30 · Status: amended by ADR-004

**Context.** We need a page to send a song around: cover, player, and downloads of the MP3, the WAV and "everything" in one zip. Free services come close but not all the way: Bandcamp converts formats and has player and cover, but has no single zip with every format and caps free downloads per month; SoundCloud offers one file only; DISCO and untitled.stream are aimed at industry sharing and are limited or paid.

**Decision.** A hand-written static page per song (HTML/CSS and a small player script, no framework, no build step). `scripts/prepare_song.py` builds the served files from the masters: a copy of the WAV, the MP3 with ID3v2.3 tags (title, artist, year, cover; the audio bytes are unchanged), the zip, a 1000 px cover for the page and link previews, and icons. The zip is built ahead, so no server is needed. Downloads use the `download` attribute to give readable file names (`Skar & Manfree, Maury J - Gianna.mp3`) while URLs stay ASCII. The Montserrat font (SIL OFL) is self-hosted so the page makes no third-party requests; there are no analytics or cookies. Pages show no personal data.

**Consequences.** Hosting is any static host that serves files of about 50 MB (see ADR-002). Each song adds roughly 100 MB to the repository (WAV twice: alone and in the zip). Adding a song means running the script and copying one HTML file. In-app browsers (Instagram, Facebook, TikTok) often block downloads: the page detects them and suggests opening Safari or Chrome.

---

## ADR-002 · Hosting: GitHub Pages

Date: 2026-11-30 · Status: accepted

**Context.** The WAV is 42.7 MB and the zip 49.6 MB. Cloudflare Pages, used for other projects, refuses files over 25 MiB, so it would need R2 for the audio (a payment method on the account and `Content-Disposition` headers on the objects, because `download` is ignored cross-origin). GitHub Pages serves files up to 100 MB (the git push limit), sites up to 1 GB, with a soft limit of 100 GB of traffic per month, for free, and supports Range requests for seeking.

**Decision.** GitHub Pages, publishing the `main` branch root, in the repository `skarmanfree/skarmanfree.github.io` of a dedicated free organisation. That repository name makes it the organisation site, so pages live at `https://skarmanfree.github.io/<slug>/`. A personal account was rejected: its URL (`https://<username>.github.io/...`) would show the owner's name. Commits use the author `Skar & Manfree <skarmanfree@users.noreply.github.com>` (set in the local git config) for the same reason.

**Consequences.** Publishing a song is a merge to `main`. Pages also serves `docs/`, `scripts/` and `README.md`: they must hold no personal data. The `og:` and canonical URLs in each page are absolute and use this host. The repository must be public on the free plan.

---

## ADR-003 · GitHub access: organisation token in the Keychain, used by this repository only

Date: 2026-11-30 · Status: accepted

**Context.** The token in the global git credential helper is a fine-grained token owned by the personal account: GitHub refuses it on `skarmanfree` repositories (403, "admin access to the organization"). No SSH key is registered. Pushes and pull requests through the REST API need a token whose resource owner is the organisation.

**Decision.** A fine-grained token with resource owner `skarmanfree` (Administration, Contents and Pull requests: read and write) lives in the macOS Keychain as `skarmanfree-github-token`. `scripts/setup-github-token.sh`, run once by the owner, stores it and sets a repository-local credential helper that reads it, after clearing the inherited helpers. The token never appears in files, command lines or logs.

**Consequences.** Other repositories keep the personal token. A new machine needs the setup script again. When the token expires, rerun the script with a new one (`-U` updates the Keychain item).

---

## ADR-004 · Several versions per page; the "download all" zip is a GitHub Release asset

Date: 2026-12-16 · Status: accepted · Amends ADR-001

**Context.** Gianna gets a second version, the Extended Mix (WAV 61.8 MB). The zip with both versions, both formats and the cover is about 120 MB: GitHub refuses files over 100 MB in a repository, so Pages cannot serve it. Alternatives considered: building the zip in the browser from the hosted files (about 120 MB held in memory, fragile on phones, lost if the page is closed); one zip per version (not "everything"); Cloudflare R2 (needs a payment method, see ADR-002).

**Decision.** A page lists every version of the song, each with its own MP3 and WAV downloads, and one player plays the selected version. MP3 and WAV files stay in the repository and are served by Pages (same origin, so the `download` attribute sets readable names, and Range requests work for the player). The zip is built into `dist/` (ignored by git) and uploaded by `scripts/upload_release.py` as an asset of a GitHub Release tagged with the song slug. Release assets take files up to 2 GB and are served with `Content-Disposition: attachment`; their names may only use `A-Za-z0-9._-`, so the readable names live inside the zip. The release is created as a draft: the owner publishes it together with the merge, because deploys are manual (it is the same step as making the page live). The old one-version zip leaves the repository.

**Consequences.** Publishing a song with a zip takes two clicks: publish the draft release, merge the PR. The page links the asset by its final URL (`/releases/download/<slug>/<name>`), which answers 404 until the release is published. The repository no longer stores the WAVs twice.
