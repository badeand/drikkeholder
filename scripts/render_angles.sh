#!/usr/bin/env bash
# Render the drink holder from several angles.
#
# Usage (from the repo root):
#   ./scripts/render_angles.sh                  # 12 angles, 1600x1200
#   ANGLES=24 ./scripts/render_angles.sh        # more angles
#   WIDTH=800 HEIGHT=600 ./scripts/render_angles.sh   # quick preview
#
# Images go to freecad/render/angles/. Save the FreeCAD file first:
# the script renders the latest saved version.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"

export FCSTD="${FCSTD:-$REPO/freecad/Drikkeholder.FCStd}"
export OUT_DIR="${OUT_DIR:-$REPO/freecad/render/angles}"
export ANGLES="${ANGLES:-12}"
export WIDTH="${WIDTH:-1600}"
export HEIGHT="${HEIGHT:-1200}"

FREECADCMD="${FREECADCMD:-}"
if [[ -z "$FREECADCMD" ]]; then
  for c in \
    "$(command -v freecadcmd 2>/dev/null || true)" \
    "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd" \
    "/Applications/FreeCAD.app/Contents/MacOS/FreeCADCmd"; do
    if [[ -n "$c" && -x "$c" ]]; then FREECADCMD="$c"; break; fi
  done
fi
if [[ -z "$FREECADCMD" ]]; then
  echo "Can't find freecadcmd. Set FREECADCMD=/path/to/freecadcmd." >&2
  exit 1
fi

if [[ -z "${POVRAY:-}" ]]; then
  POVRAY="$(command -v povray 2>/dev/null || true)"
  [[ -z "$POVRAY" && -x /opt/homebrew/bin/povray ]] && POVRAY=/opt/homebrew/bin/povray
  [[ -z "$POVRAY" && -x /usr/local/bin/povray ]] && POVRAY=/usr/local/bin/povray
fi
if [[ -z "${POVRAY:-}" ]]; then
  echo "Can't find POV-Ray. Install it with: brew install povray" >&2
  exit 1
fi
export POVRAY

echo "FreeCAD: $FREECADCMD"
echo "POV-Ray: $POVRAY"
exec "$FREECADCMD" "$REPO/scripts/render_angles.py"
