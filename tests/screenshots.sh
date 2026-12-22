#!/usr/bin/env bash
# Screenshot valtas.dev pages at phone, tablet and desktop widths in four modes:
#   done        - prefers-reduced-motion, i.e. the finished page, OS in dark mode
#   nojs        - JavaScript disabled, OS in dark mode
#   light       - the finished page with the OS in light mode
#   light-nojs  - JavaScript disabled, OS in light mode (light mode must not need JS)
# Usage: bash tests/screenshots.sh <out-dir> [mode...]    (default: all four modes)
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

# Headless Firefox reports a light OS unless told otherwise; ui.systemUsesDarkTheme is the pref it honors.
dark='user_pref("ui.systemUsesDarkTheme", 1);'
light='user_pref("ui.systemUsesDarkTheme", 0);'
declare -A pref=(
  [done]="user_pref(\"ui.prefersReducedMotion\", 1); $dark"
  [nojs]="user_pref(\"javascript.enabled\", false); $dark"
  [light]="user_pref(\"ui.prefersReducedMotion\", 1); $light"
  [light-nojs]="user_pref(\"javascript.enabled\", false); $light"
)
declare -A pages=([home]=/ [cv]=/cv/ [results]=/results/support-not-curvature/ [review]=/reviews/gallium-oxide/ [404]=/404.html)
shift
if [ $# -gt 0 ]; then modes=("$@"); else modes=(done nojs light light-nojs); fi

for mode in "${modes[@]}"; do
  [ -n "${pref[$mode]:-}" ] || { echo "unknown mode $mode"; exit 1; }
  for name in home cv results review 404; do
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
