#!/usr/bin/env python3
"""Upload dist/<slug>.zip as an asset of the GitHub Release tagged <slug> (ADR-004).

Creates the release as a DRAFT when it does not exist: drafts are private, and
the owner publishes it when the page goes live (deploys are manual). An asset
with the same name is replaced. The token comes from `git credential fill`
(the repository-local helper of ADR-003) and is never printed.

Usage (from the repository root; python.org Python needs the system CAs):
  SSL_CERT_FILE=/etc/ssl/cert.pem python3 -I scripts/upload_release.py \\
      --slug gianna --release-name "Gianna" --asset-name "Skar-and-Manfree-Maury-J-Gianna.zip"
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO_DIR = pathlib.Path(__file__).resolve().parent.parent
OWNER, REPO = "skarmanfree", "skarmanfree.github.io"


def token() -> str:
    out = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                         capture_output=True, text=True, check=True, cwd=REPO_DIR).stdout
    return next(line.split("=", 1)[1] for line in out.splitlines() if line.startswith("password="))


def call(method: str, url: str, body: bytes | None = None, content_type: str = "application/json"):
    req = urllib.request.Request(url, method=method, data=body, headers={
        "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "Content-Type": content_type,
    })
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, json.loads(raw) if raw else {}


def api(method: str, path: str, payload: dict | None = None):
    body = json.dumps(payload).encode() if payload is not None else None
    return call(method, f"https://api.github.com/repos/{OWNER}/{REPO}{path}", body)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--release-name", required=True)
    ap.add_argument("--asset-name", required=True)
    args = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9._-]+", args.asset_name):
        sys.exit("asset names may only use A-Za-z0-9._- (GitHub rewrites anything else)")
    zip_path = REPO_DIR / "dist" / f"{args.slug}.zip"
    if not zip_path.is_file():
        sys.exit(f"missing {zip_path}: run prepare_song.py first")

    code, releases = api("GET", "/releases?per_page=100")
    if code != 200:
        sys.exit(f"list releases: {code} {releases.get('message')}")
    release = next((r for r in releases if r["tag_name"] == args.slug), None)
    if release is None:
        code, release = api("POST", "/releases", {
            "tag_name": args.slug, "target_commitish": "main", "name": args.release_name, "draft": True,
            "body": f"Files of https://{REPO}/{args.slug}/ — the page links the zip below.",
        })
        if code != 201:
            sys.exit(f"create release: {code} {release.get('message')} {release.get('errors', '')}")
        print(f"created draft release {release['id']} ({args.slug})")
    else:
        print(f"release {release['id']} ({args.slug}), draft: {release['draft']}")

    for asset in release.get("assets", []):
        if asset["name"] == args.asset_name:
            code, _ = api("DELETE", f"/releases/assets/{asset['id']}")
            print(f"deleted old asset {asset['id']}: {code}")

    upload = (f"https://uploads.github.com/repos/{OWNER}/{REPO}/releases/{release['id']}/assets?"
              + urllib.parse.urlencode({"name": args.asset_name}))
    print(f"uploading {zip_path.stat().st_size / 1e6:.1f} MB …", flush=True)
    code, asset = call("POST", upload, zip_path.read_bytes(), "application/zip")
    if code != 201:
        sys.exit(f"upload: {code} {asset.get('message')} {asset.get('errors', '')}")
    print(f"uploaded {asset['name']} ({asset['size']} bytes, state {asset['state']})")
    print(f"public URL once the release is published:\n"
          f"https://github.com/{OWNER}/{REPO}/releases/download/{args.slug}/{asset['name']}")


TOKEN = token()

if __name__ == "__main__":
    main()
