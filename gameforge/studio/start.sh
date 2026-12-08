#!/bin/zsh
# 游戏工坊 Studio → http://localhost:8790
cd "$(dirname "$0")/../.."
exec ~/PixelWorkbench/.venv/bin/python gameforge/studio/server.py
