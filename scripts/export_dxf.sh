#!/usr/bin/env bash
# Export every object in the FreeCAD group "Prints" to its own DXF file.
#
# Usage (from the repo root):
#   ./scripts/export_dxf.sh                 # writes to dxf/
#   OUT_DIR=/tmp/dxf ./scripts/export_dxf.sh
#
# Save the FreeCAD file first: the script exports the latest saved version.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"

export FCSTD="${FCSTD:-$REPO/freecad/Drikkeholder.FCStd}"
export OUT_DIR="${OUT_DIR:-$REPO/dxf}"
export GROUP="${GROUP:-Prints}"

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

echo "FreeCAD: $FREECADCMD"
exec "$FREECADCMD" "$REPO/scripts/export_dxf.py"
