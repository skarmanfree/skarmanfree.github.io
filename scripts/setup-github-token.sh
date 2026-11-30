#!/bin/bash
# One-time setup, run by the owner in Terminal (it asks for the token interactively).
#
# Stores a fine-grained GitHub token whose resource owner is the `skarmanfree`
# organisation in the macOS Keychain, and makes THIS repository use it for git and
# the GitHub API. Other repositories keep using the global credential helper.
#
# Token: https://github.com/settings/personal-access-tokens/new
#   Resource owner: skarmanfree · Repository access: All repositories
#   Repository permissions: Administration, Contents, Pull requests → Read and write
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Paste the token when asked (twice; input is hidden)."
security add-generic-password -U -a skarmanfree -s skarmanfree-github-token -w

git config --local --unset-all credential.helper 2>/dev/null || true
git config --local --add credential.helper ""   # drop inherited helpers for this repo
git config --local --add credential.helper \
  '!f() { test "$1" = get || exit 0; echo username=x-access-token; echo "password=$(security find-generic-password -s skarmanfree-github-token -w)"; }; f'

# The header goes through stdin so the token never appears in the process list.
code=$(printf 'Authorization: Bearer %s\n' "$(security find-generic-password -s skarmanfree-github-token -w)" |
  curl -s -o /dev/null -w '%{http_code}' -H @- https://api.github.com/user)
if [ "$code" = 200 ]; then
  echo "OK: token saved and valid."
else
  echo "GitHub answered $code: the token looks wrong or expired."
fi
echo "If GitHub lists the token as pending, approve it in"
echo "https://github.com/organizations/skarmanfree/settings/personal-access-token-requests"
