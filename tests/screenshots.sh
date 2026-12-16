#!/usr/bin/env bash
# Screenshot valtas.dev pages at phone, tablet and desktop widths in two modes:
#   done  - prefers-reduced-motion, i.e. the finished page
#   nojs  - JavaScript disabled
# Usage: bash tests/screenshots.sh <out-dir>
set -euo pipefail
out=${1:?usage: tests/screenshots.sh <out-dir>}
mkdir -p "$out"
root=$(cd "$(dirname "$0")/.." && pwd)
port=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')

python3 -m http.server "$port" --bind 127.0.0.1 --directory "$root" >/dev/null 2>&1 &
server=$!
profiles=$(mktemp -d -p "$out" profiles.XXXX)
trap 'kill $server 2>/dev/null; rm -rf "$profiles"' EXIT
for _ in $(seq 50); do curl -s -o /dev/null "http://127.0.0.1:$port/" && break; sleep 0.1; done

declare -A pref=(
  [done]='user_pref("ui.prefersReducedMotion", 1);'
  [nojs]='user_pref("javascript.enabled", false);'
)
declare -A pages=([home]=/ [404]=/404.html)

for mode in done nojs; do
  for name in home 404; do
    for width in 360 375 390 768 1280; do
      prof=$(mktemp -d -p "$profiles")
      echo "${pref[$mode]}" > "$prof/user.js"
      height=$([ "$width" -lt 768 ] && echo 3200 || echo 2000)
      timeout 60 firefox --headless --profile "$prof" --window-size="$width,$height" \
        --screenshot "$out/$name-$mode-$width.png" "http://127.0.0.1:$port${pages[$name]}" >/dev/null 2>&1 || true
      [ -s "$out/$name-$mode-$width.png" ] && echo "ok   $name-$mode-$width.png" || echo "FAIL $name-$mode-$width.png"
    done
  done
done
