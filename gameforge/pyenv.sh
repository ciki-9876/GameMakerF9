# Picks the Python for gameforge (sourced by forge.sh, studio/start.sh, setup.sh). Needs numpy, Pillow, scipy.
# Order: $FORGE_PYTHON → ~/PixelWorkbench/.venv (the original Mac) → <workspace>/.venv (made by gameforge/setup.sh) → python3
_ws="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
for _p in "${FORGE_PYTHON:-}" "$HOME/PixelWorkbench/.venv/bin/python" "$_ws/.venv/bin/python"; do
  if [ -n "$_p" ] && [ -x "$_p" ]; then PY="$_p"; break; fi
done
PY="${PY:-$(command -v python3)}"
export FORGE_PYTHON="$PY"
