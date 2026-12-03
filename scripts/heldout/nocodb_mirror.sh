#!/usr/bin/env bash
# nocodb_mirror.sh — local mirror of the nocodb repository for the benchmark's X6 checkouts (D65, 3 Dec 2026).
#
#   bash scripts/heldout/nocodb_mirror.sh setup    clone a mirror once (retries), then point git at it
#   bash scripts/heldout/nocodb_mirror.sh remove   undo the redirect (the mirror folder is kept)
#
# Why: `defects4rest checkout -p nocodb` clones the whole nocodb repository from GitHub for every version; on a slow
# connection one clone timed out mid-transfer and another exceeded 30 min. The mirror has the same objects and refs
# (pull-request refs included); git's url.<base>.insteadOf makes the benchmark's own clone read it locally. The
# benchmark code and the versions it checks out are unchanged.
set -euo pipefail
URL="https://github.com/nocodb/nocodb.git"
MIRROR="$HOME/mirrors/nocodb.git"

case "${1:-}" in
  setup)
    mkdir -p "$(dirname "$MIRROR")"
    if [ ! -d "$MIRROR" ]; then
      for i in 1 2 3 4 5; do
        if git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=120 clone --mirror "$URL" "$MIRROR.tmp"; then
          mv "$MIRROR.tmp" "$MIRROR"; break
        fi
        rm -rf "$MIRROR.tmp"; echo "mirror clone attempt $i failed; retrying in 30 s" >&2; sleep 30
      done
      [ -d "$MIRROR" ] || { echo "mirror clone failed 5 times" >&2; exit 1; }
    else
      for i in 1 2 3; do git -C "$MIRROR" fetch origin && break; sleep 20; done  # no --prune: it would delete the restdd-pin branches
    fi
    git config --global url."file://$MIRROR".insteadOf "$URL"
    echo "mirror ready: $MIRROR ($(du -sh "$MIRROR" | cut -f1)); git now reads $URL from it"
    ;;
  remove)
    git config --global --unset-all url."file://$MIRROR".insteadOf || true
    echo "redirect removed; git reads $URL from GitHub again (mirror kept at $MIRROR)"
    ;;
  *) echo "usage: $0 setup|remove" >&2; exit 2 ;;
esac
