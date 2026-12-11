#!/usr/bin/env python3
"""把用到 gameforge/kits 的页面打成单文件：importmap 里指向本地 .js 的条目换成 data: URL。
这样双击 file:// 也能打开（浏览器不允许 file:// 页面用相对路径加载 ES 模块）。three.js 仍走 CDN，需要联网。
用法: python3 inline_kit.py <页面.html> <输出.html>"""
import base64, json, os, re, sys
src, out = sys.argv[1], sys.argv[2]
html = open(src, encoding='utf-8').read()
m = re.search(r'<script type="importmap">(.*?)</script>', html, re.S)
imap = json.loads(m.group(1))
for k, v in imap['imports'].items():
    if v.startswith('http') or v.startswith('data:'):
        continue
    path = os.path.normpath(os.path.join(os.path.dirname(src), v))
    code = open(path, encoding='utf-8').read()
    imap['imports'][k] = 'data:text/javascript;base64,' + base64.b64encode(code.encode('utf-8')).decode()
html = html[:m.start(1)] + '\n' + json.dumps(imap, ensure_ascii=False, indent=1) + '\n' + html[m.end(1):]
# 页面声明的资源（<meta name="gf-assets" content="a.glb b.png">）也内嵌成 data: URL，放进 window.__ASSETS
am = re.search(r'<meta name="gf-assets" content="([^"]*)">', html)
if am:
    mime = {'.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg', '.json': 'application/json'}
    assets = {}
    for name in am.group(1).split():
        b = open(os.path.join(os.path.dirname(src), name), 'rb').read()
        assets[name] = 'data:%s;base64,%s' % (mime.get(os.path.splitext(name)[1], 'application/octet-stream'), base64.b64encode(b).decode())
    tag = '<script>window.__ASSETS=' + json.dumps(assets) + ';</script>\n'
    i = html.index('<script type="importmap">'); html = html[:i] + tag + html[i:]
open(out, 'w', encoding='utf-8').write(html)
print('wrote', out, len(html), 'bytes')
