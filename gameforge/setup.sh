#!/bin/bash
# 新电脑一次性准备：Python 依赖、工坊自带的 OpenCode，并检查 Godot、Claude Code。可以重复运行。
#   ./gameforge/setup.sh
set -u
cd "$(dirname "$0")/.."
ok() { printf '  \033[32m✓\033[0m %s\n' "$1"; }
no() { printf '  \033[33m!\033[0m %s\n' "$1"; }
echo "游戏工坊 · 环境准备（$(pwd)）"

. gameforge/pyenv.sh
if ! "$PY" -c "import numpy, PIL, scipy" 2>/dev/null; then
  echo "· 建 .venv 并装 numpy / Pillow / scipy …"
  python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q numpy Pillow scipy || { no "Python 依赖没装上，检查 python3 和网络"; exit 1; }
  unset FORGE_PYTHON PY; . gameforge/pyenv.sh
fi
ok "Python：$PY"

"$PY" gameforge/studio/opencode_bundle.py && ok "OpenCode（工坊自带）已就绪" || no "OpenCode 没下载成功，面板 ⚙ 设置里可以再试"

GODOT="${GODOT_BIN:-}"
for g in "$GODOT" /Applications/Godot.app/Contents/MacOS/Godot "$HOME/Applications/Godot.app/Contents/MacOS/Godot" "$HOME/Downloads/Godot.app/Contents/MacOS/Godot" "$(command -v godot 2>/dev/null)"; do
  [ -n "$g" ] && [ -x "$g" ] && { GODOT="$g"; break; }
done
if [ -n "$GODOT" ] && [ -x "$GODOT" ]; then ok "Godot：$("$GODOT" --version 2>/dev/null | head -1)（$GODOT）"
else no "没找到 Godot 4.7。网页版游戏不需要它；要做 Godot 版，去 https://godotengine.org/download 下载放进 /Applications（或设 GODOT_BIN）"; fi

if command -v claude >/dev/null || [ -x "$HOME/.local/bin/claude" ]; then ok "Claude Code 已安装（没登录过的话先在终端运行一次 claude）"
else no "没有 Claude Code（可选）。用 Claude 当工匠：curl -fsSL https://claude.ai/install.sh | bash，然后运行 claude 登录。不装也行，面板里选 OpenCode。"; fi

echo "完成。启动面板：./gameforge/studio/start.sh  → http://localhost:8790/studio"
