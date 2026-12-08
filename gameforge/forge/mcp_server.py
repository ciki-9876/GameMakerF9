"""Minimal MCP server over stdio (JSON-RPC 2.0, newline-delimited), standard library only.
Exposes every tool in forge.tools. Register with Claude Code via .mcp.json:
  {"mcpServers": {"gameforge": {"command": "<游戏工坊>/gameforge/forge.sh", "args": ["mcp"]}}}
"""
import json
import sys
import traceback

from . import tools

PROTOCOL = "2025-06-18"


def _send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()


def handle(req):
    m, rid = req.get("method"), req.get("id")
    if m == "initialize":
        ver = (req.get("params") or {}).get("protocolVersion", PROTOCOL)
        return {"protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "gameforge", "version": "0.1.0"},
                "instructions": "Game-dev toolkit: voxel/pixel assets, characters, VFX, UI, Godot, design docs, "
                                "narrative, balance, levels, SFX, QA. Read the matching gameforge-* skill before use."}
    if m == "ping":
        return {}
    if m == "tools/list":
        return {"tools": [{"name": t["name"], "description": t["description"], "inputSchema": t["inputSchema"]}
                          for t in tools.TOOLS.values()]}
    if m == "tools/call":
        p = req.get("params") or {}
        try:
            res = tools.call(p.get("name"), p.get("arguments") or {})
            text = json.dumps(res, ensure_ascii=False, indent=1, default=str)
            chk = res.get("check") if isinstance(res, dict) else None
            return {"content": [{"type": "text", "text": text}],
                    "isError": bool(chk and not chk.get("passed", True) and False)}
        except Exception as e:  # report tool errors as tool results, not protocol errors
            return {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"}],
                    "isError": True}
    if rid is None:
        return None
    raise ValueError(f"method not found: {m}")


def serve():
    tools.load_all()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
            continue
        rid = req.get("id")
        try:
            res = handle(req)
            if rid is not None:
                _send({"jsonrpc": "2.0", "id": rid, "result": res})
        except Exception as e:
            if rid is not None:
                _send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": str(e)}})
