#!/bin/bash
# 游戏工坊 Studio → http://localhost:8790
# 第一次在新电脑上运行时，面板会在后台把工坊自带的 OpenCode 下载到 .tools/（约 200 MB，只下一次）。
cd "$(dirname "$0")/../.."
. gameforge/pyenv.sh
exec "$PY" gameforge/studio/server.py
