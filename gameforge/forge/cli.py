"""forge CLI: `forge <tool> [--json '{...}'] [key=value ...]`, `forge list`, `forge mcp` (stdio MCP server).

Examples:
  forge char_render recipe=projects/ember_crypt/specs/char/hero.json
  forge vfx_render --json '{"recipe": {"name": "fx_hit", "effect": "hit", "size": 20, "frames": 5}}'
"""
import json
import sys

from . import tools


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    tools.load_all()
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        argv = ["list"]
    cmd = argv.pop(0)
    if cmd == "list":
        for t in tools.TOOLS.values():
            print(f"{t['name']:<18} {t['description'][:110]}")
        return 0
    if cmd == "mcp":
        from .mcp_server import serve
        serve()
        return 0
    args = {}
    while argv:
        a = argv.pop(0)
        if a == "--json":
            args.update(json.loads(argv.pop(0)))
        elif "=" in a:
            k, v = a.split("=", 1)
            try:
                args[k] = json.loads(v)
            except json.JSONDecodeError:
                args[k] = v
    res = tools.call(cmd, args)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    chk = res.get("check") if isinstance(res, dict) else None
    return 0 if not chk or chk.get("passed", True) else 1


if __name__ == "__main__":
    sys.exit(main())
