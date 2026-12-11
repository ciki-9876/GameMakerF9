/* 游戏工坊 Studio — 模块、项目记忆、设计图纸. Loaded after app.js and uses its helpers (h, api, toast, Sound, md, esc,
   Sheet, Library, W). A game is cut into modules (系统, 关卡与地图, 角色, 敌人, 物品与卡牌, 数值 …); each module page shows
   what the project has for it — a visual summary, its design docs, editable data tables, assets and code — and can be
   bound to the chat or saved as a 设计图纸 (blueprint) that other projects reuse. */

const MOD_ALWAYS = ["concept", "system"];

ProjectView.prototype.modulesView = function () {
  const wrap = h("div", { class: "modview" }, h("div", { class: "empty compact" }, "正在整理模块…"));
  this.loadMods().then((o) => (o ? this.drawModules(wrap, o) : wrap.replaceChildren(h("div", { class: "empty" }, "模块读取失败，稍后再试"))));
  return wrap;
};

ProjectView.prototype.drawModules = function (wrap, o) {
  const byId = Object.fromEntries(o.modules.map((m) => [m.id, m]));
  const en = o.modules.filter((m) => o.enabled.includes(m.id)), off = o.modules.filter((m) => !o.enabled.includes(m.id));
  if (!byId[this.modSub] || !o.enabled.includes(this.modSub)) this.modSub = (en.find((m) => m.count && m.id !== "concept") || en[0] || o.modules[1]).id;
  const page = h("div", { class: "modpage" });
  const pick = (id) => { this.modSub = id; history.replaceState(null, "", `#/p/${this.id}/modules/${id}`); Sound.click(); draw(); };
  let more = false;
  const rail = h("div", { class: "modrail" });
  const drawRail = () => rail.replaceChildren(
    h("div", { class: "modrail-h" }, `本作用到的模块 · ${en.length}`),
    ...en.map((m) => h("button", { class: "modtab" + (m.id === this.modSub ? " on" : "") + (m.count ? "" : " empty"), onclick: () => pick(m.id) },
      h("span", { class: "mi" }, m.icon), h("span", { class: "mn" }, m.name), h("b", {}, m.count || ""))),
    h("button", { class: "modmore", onclick: () => { more = !more; drawRail(); } }, more ? "收起" : `＋ 更多模块 · ${off.length}`),
    ...(more ? off.map((m) => h("div", { class: "modoff" }, h("span", { class: "mi" }, m.icon), h("span", { class: "mn", title: m.desc }, m.name),
      h("button", { class: "btn small", onclick: async () => { await api.post("/api/modules/enable", { project: this.id, module: m.id, on: true }); this.modSub = m.id; toast(m.icon, `启用了「${m.name}」`, "可以绑定到对话，让工匠开始设计"); this.tab("modules", true); } }, "启用"))) : []));
  const draw = () => { drawRail(); page.replaceChildren(this.modulePage(byId[this.modSub], o)); };
  wrap.className = "modview";
  wrap.replaceChildren(rail, page);
  draw();
};

ProjectView.prototype.modulePage = function (m, o) {
  const v = this.v;
  const chip = (n, label) => h("span", { class: "modstat" + (n ? "" : " zero") }, h("b", {}, n), label);
  const canPrint = m.code.length || m.docs.length;
  const actions = h("div", { class: "modact" },
    h("button", { class: "btn", title: "把对话绑定到这个模块：之后的需求按这个模块设计，产出放进这里", onclick: () => { this.chat.bind(m.id); toast(m.icon, `对话已绑定「${m.name}」`, "在右边说需求就行；不属于这个模块的需求，工匠会先提出来"); } }, "💬 绑定到对话"),
    h("button", { class: "btn hot", disabled: !canPrint, title: canPrint ? "让工匠把这个模块的功能封装成可复用的技术方案，存进图纸库，其他项目可以直接取用" : "模块里还没有文稿或代码", onclick: () => Blueprints.saveFrom(this, m) }, "📐 保存为设计图纸"),
    MOD_ALWAYS.includes(m.id) ? null : h("button", { class: "iconbtn small", title: "在本项目里停用这个模块（只是不显示，文件不动）", onclick: async () => {
      if (!confirm(`停用「${m.name}」？只是不再显示这个模块页，项目文件不会改动，随时可以重新启用。`)) return;
      await api.post("/api/modules/enable", { project: this.id, module: m.id, on: false }); this.modSub = null; this.tab("modules", true);
    } }, "⏻"));
  const page = [h("div", { class: "modhead" }, h("div", { class: "modicon" }, m.icon), h("div", { class: "grow" }, h("h3", {}, m.name), h("p", {}, m.desc),
    h("div", { class: "modstats" }, chip(m.docs.length, "篇文稿"), chip(m.tables.length, "张数据表"), chip(m.assets.length, "份资产"), chip(m.code.length, "个代码文件"))), actions)];
  if (!m.count) {
    page.push(h("div", { class: "empty modempty" }, h("div", {}, h("b", {}, "这个模块还是空的"), `把对话绑定到「${m.name}」，说说你想要什么，工匠会按这个模块来设计、写文稿和代码，产出会出现在这里。`,
      h("div", { class: "row mt" }, h("button", { class: "btn hot", onclick: () => { this.chat.bind(m.id); this.chat.input.focus(); } }, "💬 绑定并开始")))));
    return h("div", {}, page);
  }
  const viz = this.modViz(m);
  if (viz) page.push(h("div", { class: "modsec" }, h("div", { class: "grouph" }, "总览"), viz));
  if (m.docs.length) page.push(h("div", { class: "modsec" }, h("div", { class: "grouph" }, `设计文稿 · ${m.docs.length}`),
    h("div", { class: "doclist" }, m.docs.map((d) => h("div", { class: "doc", title: "打开文稿", onclick: () => { Library.openAfter = d.path; location.hash = `#/p/${this.id}/docs`; } },
      h("b", {}, d.title || d.id), h("span", {}, `${d.id} · ${d.type || "note"} · ${d.status || "—"}${d.also ? " · 也属于" + ((o.modules.find((x) => x.id === d.also) || {}).name || d.also) : ""}`))))));
  if (m.tables.length) {
    const sec = h("div", { class: "modsec" }, h("div", { class: "grouph" }, `数据表 · ${m.tables.length}`, h("span", { class: "note s" }, "  改完点“保存并重建”，游戏里马上生效")));
    m.tables.forEach((t, k) => {
      const d = v.design.find((x) => x.path === t.path);
      if (!d) return;
      const det = h("details", { class: "modtable", open: k < 2 }, h("summary", {}, h("b", {}, t.table), h("span", {}, ` ${t.doc} · ${t.rows} 行`)));
      det.append(this.dataGrid(d, t.index));
      sec.append(det);
    });
    page.push(sec);
  }
  const assets = v.asset_list.filter((a) => a.kind !== "audio" && m.assets.includes(a.name));
  const sounds = (v.asset_list.find((a) => a.kind === "audio")?.sounds || []).filter((s) => m.assets.includes(s.name));
  if (assets.length || sounds.length) page.push(h("div", { class: "modsec" }, h("div", { class: "grouph" }, `资产 · ${assets.length + sounds.length}`),
    h("div", { class: "gal" }, assets.map((a) => this.assetCard(a)), sounds.map((s) => this.soundCard(s)))));
  if (m.code.length) page.push(h("div", { class: "modsec" }, h("div", { class: "grouph" }, `代码 · ${m.code.length}`),
    h("div", { class: "codelist" }, m.code.map((f) => h("button", { class: "codefile", onclick: () => CodeView.open(this, f) }, h("span", {}, "📄"), h("code", {}, f.replace(/^code\//, "")))))));
  return h("div", {}, page);
};

/* ---- per-module overview pictures */
ProjectView.prototype.modViz = function (m) {
  const v = this.v;
  const tables = m.tables.map((t) => { const d = v.design.find((x) => x.path === t.path); return d ? { ...t, rows: d.data?.[t.index]?.rows, key: d.data?.[t.index]?.key || "id" } : null; }).filter((t) => t && Array.isArray(t.rows));
  const label = (r) => String(r.name ?? r.zh ?? r.title ?? r.label ?? r.id ?? "");
  if (m.id === "system") return sysGraph(v.design.filter((d) => d.type === "system"));
  if (m.id === "level") {
    const parts = [];
    if (v.levels || v.rooms) parts.push(this.levelsView());
    for (const t of tables) { const g = mapGraph(t) || rowSpec(t); if (g) parts.push(h("div", { class: "vizcap" }, `${t.table}（${t.doc}）`), g); }
    for (const t of tables) { if (parts.length > 4) break; const sq = seqStrip(t); if (sq) parts.push(h("div", { class: "vizcap" }, `${t.table} 的顺序`), sq); }
    return parts.length ? h("div", {}, parts) : null;
  }
  if (["character", "enemy", "item"].includes(m.id)) {
    const t = tables.find((x) => x.rows.length && x.table !== "strings");
    if (!t) return null;
    const byName = Object.fromEntries(v.asset_list.map((a) => [a.name, a]));
    return h("div", { class: "rowcards" }, t.rows.slice(0, 40).map((r) => {
      const a = byName[r.sprite] || byName[r.id] || byName[r.asset];
      const nums = Object.entries(r).filter(([k, x]) => typeof x === "number" && k !== t.key).slice(0, 6);
      const tag = r.type || r.kind || r.rarity || r.ai || "";
      return h("div", { class: "rowcard" + (tag ? " t-" + String(tag).replace(/\W/g, "") : "") },
        a?.sprite?.anims?.length ? spriteCanvas(a.sprite, 80) : a?.preview ? h("img", { class: "px", src: a.preview, loading: "lazy" }) : h("div", { class: "rc-ico" }, m.icon),
        h("b", {}, label(r)), h("span", { class: "rc-id" }, r[t.key] + (tag ? " · " + tag : "")),
        nums.length ? h("div", { class: "rc-stats" }, nums.map(([k, x]) => h("span", {}, h("i", {}, k), x))) : null);
    }));
  }
  if (m.id === "numbers") {
    const all = tables.length ? tables : [];
    const charts = [];
    for (const t of all) for (const col of Object.keys(t.rows[0] || {})) {
      const ys = t.rows.map((r) => r[col]).filter((x) => typeof x === "number");
      if (ys.length >= 3 && new Set(ys).size > 1) charts.push(spark(`${t.table}.${col}`, ys));
      if (charts.length >= 12) break;
    }
    const pics = (v.review || []).filter((u) => /numbers\//.test(u)).slice(0, 6);
    return charts.length || pics.length ? h("div", {}, charts.length ? h("div", { class: "sparks" }, charts) : null, pics.length ? h("div", { class: "shots" }, pics.map((u) => h("img", { src: u }))) : null) : null;
  }
  if (m.id === "ui") {
    const t = tables.find((x) => x.table === "strings");
    if (!t) return null;
    const langs = Object.keys(t.rows[0] || {}).filter((k) => k !== t.key);
    return h("div", { class: "langbars" }, h("div", { class: "note s" }, `界面文字 ${t.rows.length} 条`), langs.map((l) => {
      const n = t.rows.filter((r) => String(r[l] ?? "").trim()).length, pc = Math.round((n / Math.max(1, t.rows.length)) * 100);
      return h("div", { class: "langbar" }, h("b", {}, l), h("div", { class: "lbar" }, h("i", { style: { width: pc + "%" } })), h("span", {}, `${n}/${t.rows.length}`));
    }));
  }
  if (m.id === "tech") return h("div", { class: "note" }, `平台：${v.platform === "web" ? "网页（Canvas + ES 模块，不用打包）" : "Godot 4"} · 题材包：${v.genre || "—"} · 项目代码 ${m.code.length} 个文件（只有放在 code/ 里的是本项目自己的，其余来自共用核心和玩法包）`);
  return null;
};

function svgEl(markup, w, hgt) {
  const box = h("div", { class: "vizsvg" });
  box.innerHTML = `<svg viewBox="0 0 ${w} ${hgt}" width="100%" preserveAspectRatio="xMidYMid meet">${markup}</svg>`;
  return box;
}

function sysGraph(docs) {
  if (!docs.length) return null;
  const n = docs.length, W = 640, H = Math.max(240, 60 + n * 22), cx = W / 2, cy = H / 2, R = Math.min(W, H) / 2 - 50;
  const pos = Object.fromEntries(docs.map((d, i) => [d.id, [cx + R * Math.cos((i / n) * Math.PI * 2 - Math.PI / 2), cy + R * Math.sin((i / n) * Math.PI * 2 - Math.PI / 2)]]));
  let edges = "";
  for (const d of docs) for (const l of d.links || []) if (pos[l] && l !== d.id) { const [a, b] = [pos[d.id], pos[l]]; edges += `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" class="ve"/>`; }
  const nodes = docs.map((d) => { const [x, y] = pos[d.id]; const t = esc(d.title || d.id); return `<g class="vn s-${esc(d.status || "draft")}"><circle cx="${x}" cy="${y}" r="9"/><text x="${x}" y="${y - 14}" text-anchor="middle">${t}</text></g>`; }).join("");
  const purpose = (d) => { const mm = (d.body || "").match(/##\s*目的\s*\n+([\s\S]*?)(?:\n##|$)/); return mm ? mm[1].replace(/[#*`>\-\n]+/g, " ").trim().slice(0, 80) : ""; };
  return h("div", {}, svgEl(edges + nodes, W, H), h("div", { class: "note s" }, "连线是文稿之间的引用关系；点下面的卡片打开文稿。"),
    h("div", { class: "syscards" }, docs.map((d) => h("div", { class: "syscard", onclick: () => { Library.openAfter = d.path; location.hash = `#/p/${P.id}/docs`; } },
      h("b", {}, d.title || d.id), h("span", { class: "st s-" + (d.status || "draft") }, { draft: "草稿", review: "待审", approved: "已定" }[d.status] || d.status || ""), h("p", {}, purpose(d) || d.id)))));
}

/* a table whose rows point at each other (next / to / links / children …) is a map: draw it in layers */
function mapGraph(t) {
  const keys = new Set(t.rows.map((r) => String(r[t.key])));
  if (keys.size < 3) return null;
  const refCol = Object.keys(t.rows[0] || {}).filter((c) => c !== t.key).find((c) => {
    const hits = t.rows.filter((r) => [].concat(r[c] ?? []).some((x) => keys.has(String(x)))).length;
    return hits >= Math.max(2, t.rows.length * 0.3);
  });
  if (!refCol) return null;
  const out = Object.fromEntries(t.rows.map((r) => [String(r[t.key]), [].concat(r[refCol] ?? []).map(String).filter((x) => keys.has(x))]));
  const layerCol = ["row", "floor", "depth", "layer", "act", "y", "level", "step"].find((c) => t.rows.every((r) => typeof r[c] === "number"));
  const depth = {};
  if (layerCol) t.rows.forEach((r) => (depth[r[t.key]] = r[layerCol]));
  else {
    const inc = new Set(Object.values(out).flat());
    let front = [...keys].filter((k) => !inc.has(k)); if (!front.length) front = [[...keys][0]];
    front.forEach((k) => (depth[k] = 0));
    for (let i = 0; i < 60 && front.length; i++) { const nx = []; for (const k of front) for (const o of out[k] || []) if (depth[o] === undefined) { depth[o] = depth[k] + 1; nx.push(o); } front = nx; }
    [...keys].forEach((k) => depth[k] ??= 0);
  }
  const layers = {};
  t.rows.forEach((r) => (layers[depth[r[t.key]]] ||= []).push(r));
  const ls = Object.keys(layers).map(Number).sort((a, b) => a - b);
  const W = 640, H = Math.max(160, ls.length * 64 + 30), pos = {};
  ls.forEach((L, li) => layers[L].forEach((r, i) => { pos[r[t.key]] = [((i + 1) / (layers[L].length + 1)) * W, H - 24 - li * ((H - 48) / Math.max(1, ls.length - 1))]; }));
  let edges = "";
  for (const [k, os] of Object.entries(out)) for (const o of os) if (pos[k] && pos[o]) edges += `<line x1="${pos[k][0]}" y1="${pos[k][1]}" x2="${pos[o][0]}" y2="${pos[o][1]}" class="ve"/>`;
  const kindOf = (r) => String(r.kind ?? r.type ?? r.room ?? "");
  const nodes = t.rows.map((r) => { const [x, y] = pos[r[t.key]]; const kd = esc(kindOf(r)); const lb = esc(String(r.name ?? r.title ?? kindOf(r) ?? r[t.key]).slice(0, 8));
    return `<g class="vn k-${kd.replace(/\W/g, "")}"><circle cx="${x}" cy="${y}" r="11"/><text x="${x}" y="${y + 26}" text-anchor="middle">${lb}</text></g>`; }).join("");
  return h("div", {}, svgEl(edges + nodes, W, H + 20), h("div", { class: "note s" }, `由数据表 ${t.table} 画出：节点 ${t.rows.length} 个，按「${refCol}」连线${layerCol ? `，按「${layerCol}」分层` : ""}，从下往上走。`));
}

/* a table of map rows (how many nodes per row, which kinds can appear) is a generation rule: draw one example map */
function rowSpec(t) {
  const cnt = ["nodes", "width", "count", "slots", "rooms"].find((c) => t.rows.length >= 3 && t.rows.every((r) => typeof r[c] === "number"));
  if (!cnt) return null;
  const mix = Object.keys(t.rows[0]).find((c) => t.rows.every((r) => r[c] && typeof r[c] === "object" && !Array.isArray(r[c])));
  const order = ["n", "row", "floor", "depth", "layer", "step"].find((c) => t.rows.every((r) => typeof r[c] === "number"));
  const rows = order ? [...t.rows].sort((a, b) => a[order] - b[order]) : t.rows;
  const W = 640, H = rows.length * 58 + 30, pos = [];
  const NAME = { fight: "战", elite: "精", rest: "休", treasure: "宝", boss: "王", shop: "店", event: "?" };
  rows.forEach((r, li) => {
    const n = r[cnt], y = H - 24 - li * ((H - 48) / Math.max(1, rows.length - 1));
    const w = mix ? r[mix] : {}, tot = Object.values(w).reduce((a, b) => a + (+b || 0), 0) || 1;
    const kinds = []; for (const [k, x] of Object.entries(w)) for (let i = 0; i < Math.round(((+x || 0) / tot) * n); i++) kinds.push(k);
    while (kinds.length < n) kinds.push(Object.keys(w)[0] || ""); 
    pos.push(Array.from({ length: n }, (_, i) => ({ x: ((i + 1) / (n + 1)) * W, y, k: kinds[i] })));
  });
  let edges = "";
  for (let li = 0; li + 1 < pos.length; li++) for (const a of pos[li]) { const nx = [...pos[li + 1]].sort((p, q) => Math.abs(p.x - a.x) - Math.abs(q.x - a.x)).slice(0, pos[li + 1].length > 1 ? 2 : 1);
    for (const b of nx) edges += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" class="ve"/>`; }
  const nodes = pos.flat().map((p) => `<g class="vn k-${esc(p.k).replace(/\W/g, "")}"><circle cx="${p.x}" cy="${p.y}" r="12"/><text x="${p.x}" y="${p.y + 4}" text-anchor="middle">${esc(NAME[p.k] || p.k.slice(0, 1))}</text></g>`).join("");
  const labels = rows.map((r, li) => `<text class="rl" x="8" y="${pos[li][0]?.y + 4}">${esc(String(r[t.key]))}</text>`).join("");
  return h("div", {}, svgEl(edges + nodes + labels, W, H), h("div", { class: "note s" }, `数据表 ${t.table} 是地图的生成规则：每一行有几个房间（${cnt}）${mix ? `、可能出现什么房间（${mix}）` : ""}。上面是按规则摆出的一张示意图，从下往上走；实际每局随机。`));
}

function seqStrip(t) {
  if (t.rows.length < 3 || !t.rows.some((r) => r.kind || r.type || r.enemies)) return null;
  return h("div", { class: "seqstrip" }, t.rows.slice(0, 24).map((r, i) => h("div", { class: "seqnode k-" + String(r.kind ?? r.type ?? "").replace(/\W/g, "") },
    h("i", {}, i + 1), h("b", {}, String(r.name ?? r.title ?? r.kind ?? r.id ?? "")), h("span", {}, [].concat(r.enemies ?? r.id ?? []).join("、")))));
}

function spark(name, ys) {
  const W = 180, H = 54, lo = Math.min(...ys), hi = Math.max(...ys), sx = (i) => 4 + (i / (ys.length - 1)) * (W - 8), sy = (y) => H - 6 - ((y - lo) / (hi - lo || 1)) * (H - 14);
  const box = h("div", { class: "spark" }, h("b", {}, name), h("span", {}, `${lo} → ${hi} · ${ys.length} 个值`));
  box.append(svgEl(`<polyline class="sp" points="${ys.map((y, i) => `${sx(i)},${sy(y)}`).join(" ")}"/>`, W, H));
  return box;
}

/* ---- read-only code viewer for a module's files */
const CodeView = {
  async open(pv, path) {
    const r = await api.get(`/api/code?project=${encodeURIComponent(pv.id)}&path=${encodeURIComponent(path)}`);
    if (r.error) return toast("⚠️", "打不开文件", r.error);
    const { body } = Sheet.open(path, `${r.lines} 行 · 只读；要改就告诉工匠`);
    const pre = h("pre", { class: "codeview" });
    pre.innerHTML = r.text.split("\n").map((l, i) => `<span class="ln">${i + 1}</span>${esc(l)}`).join("\n");
    body.append(pre);
  },
};

/* ---- 项目记忆: shared by every conversation of the project, read by the craftsman every turn */
const Memory = {
  KINDS: { preference: "偏好", lesson: "教训", decision: "决定", convention: "约定", fact: "事实", todo: "待办" },
  async open(pv) {
    Sound.click();
    const { close, body } = Sheet.open("项目记忆", "所有会话共用：工匠每轮都会读。长期有效的偏好、决定、约定放这里；工匠也会自己记下你说过的这类事");
    void close;
    const draw = async () => {
      const r = await api.get(`/api/memory/${pv.id}`);
      if (r.error) return body.replaceChildren(h("div", { class: "empty" }, r.error));
      const kind = h("select", { class: "field" }, Object.entries(Memory.KINDS).map(([k, n]) => h("option", { value: k }, n)));
      const text = h("input", { class: "field grow", placeholder: "例如：美术统一用暖色，不要纯黑描边" });
      const add = async () => { const t = text.value.trim(); if (!t) return text.focus(); const x = await api.post("/api/memory/note", { project: pv.id, text: t, kind: kind.value }); if (x.error) return toast("⚠️", "没记上", x.error); Sound.click(); draw(); };
      text.onkeydown = (e) => { if (e.key === "Enter" && !e.isComposing) add(); };
      const groups = {};
      for (const e of r.entries) (groups[e.label] ||= []).push(e);
      const list = Object.keys(groups).length ? Object.entries(groups).map(([lb, es]) => h("div", { class: "memgroup" }, h("div", { class: "grouph" }, `${lb} · ${es.length}`),
        es.map((e) => h("div", { class: "memrow" }, h("span", { class: "grow" }, e.text), e.date ? h("i", {}, e.date) : null,
          h("button", { class: "iconbtn s", title: "忘掉这一条", onclick: async () => { await api.post("/api/memory/forget", { project: pv.id, match: e.text }); draw(); } }, "✕")))))
        : [h("div", { class: "empty compact" }, "还没有项目记忆。说一句长期有效的要求，或者在下面直接加。")];
      const raw = h("textarea", { class: "field rawedit mem", spellcheck: "false" }); raw.value = r.text;
      const rawBox = h("div", { class: "hidden" }, raw, h("div", { class: "row mt" }, h("span", { class: "note s grow" }, r.path),
        h("button", { class: "btn small hot", onclick: async () => { const x = await api.post("/api/memory", { project: pv.id, text: raw.value }); if (x.error) return toast("⚠️", "没保存", x.error); toast("🧠", "项目记忆已保存", `${x.entries} 条`); draw(); } }, "保存全文")));
      const st = r.stats || {};
      const warn = st.over ? h("div", { class: "memwarn" }, h("b", {}, "🧹 该整理了"),
        h("span", {}, `记忆有 ${st.chars} 字，超过了每轮能带上的 ${st.limit} 字：偏好、教训、决定始终完整带上，较早的 ${st.dropped} 条约定、事实或待办这轮没带上。把过时的删掉，或把几条合成一条。`)) : null;
      body.replaceChildren(...[warn, h("div", { class: "row memadd" }, kind, text, h("button", { class: "btn hot", onclick: add }, "记下"))].filter(Boolean), ...list,
        h("button", { class: "btn small ghost mt", onclick: () => rawBox.classList.toggle("hidden") }, "编辑全文（Markdown）"), rawBox);
    };
    draw().then(() => pv.chat?.loadDecisions?.());
  },
};

/* ---- 待你决定: the project's decision ledger (design/plan/plan-decisions.md), shown above the chat while anything waits.
   Answering sends a 【答复 Dxx】 message; the server closes the decision at once and the craftsman acts on the answer. */
const Decisions = {
  strip(chat, list) {
    const n = list.length;
    if (!n) return [];
    const open = chat.decOpen ?? n <= 2;
    const card = (d) => {
      const reply = (text) => { chat.input.value = `【答复 ${d.id}】${text}`; chat.send(); };
      const wait = d.status === "waiting_env";
      return h("div", { class: "deccard" + (wait ? " wait" : "") },
        h("div", { class: "dechd" }, h("span", { class: "decid" }, d.id), h("b", {}, d.title), wait ? h("i", { class: "tag" }, "等外部条件") : null),
        d.context ? h("p", {}, d.context) : null,
        d.recommend ? h("p", { class: "decrec" }, h("span", {}, "工匠建议"), d.recommend) : null,
        wait && d.answer ? h("p", { class: "note s" }, `已答：${d.answer}`) : null,
        h("div", { class: "decbtns" }, ...[
          d.recommend && !wait ? h("button", { class: "btn small hot", title: `发送「【答复 ${d.id}】同意你的建议」`, onclick: () => reply(`同意你的建议：${d.recommend}`) }, "同意建议") : null,
          ...(d.options || []).filter((o) => o !== d.recommend).map((o) => h("button", { class: "btn small", title: "选这个", onclick: () => reply(`选：${o}`) }, o.length > 18 ? o.slice(0, 17) + "…" : o)),
          h("button", { class: "btn small ghost", title: "在输入框里写你的答复", onclick: () => { chat.input.value = `【答复 ${d.id}】`; chat.input.focus(); } }, "写回复")].filter(Boolean)));
    };
    return [h("button", { class: "dectoggle", onclick: () => { chat.decOpen = !open; chat.drawDecisions(); Sound.click(); } },
      h("span", { class: "decdot" }), h("b", {}, `待你决定 ${n}`), h("span", {}, open ? "收起" : list.slice(0, 2).map((d) => d.id + " " + d.title).join(" · ")), h("i", {}, open ? "▴" : "▾")),
    open ? h("div", { class: "declist" }, list.map(card)) : null].filter(Boolean);
  },
};

/* ---- 设计图纸: features saved from a module as reusable technical plans */
const Blueprints = {
  q: "", mod: "",
  saveFrom(pv, m) {
    const { close, body } = Sheet.open(`把「${m.name}」保存为设计图纸`, "工匠会读这个模块的文稿和代码，整理成能在别的项目复用的技术方案（代码 + 文稿 + 接入步骤 + 验证方法），存进图纸库");
    const what = [m.docs.length && `${m.docs.length} 篇文稿`, m.tables.length && `${m.tables.length} 张数据表`, m.code.length && `${m.code.length} 个代码文件`].filter(Boolean).join("、");
    body.append(...[h("p", {}, `模块里现在有：${what || "—"}。`),
      m.code.length ? null : h("p", { class: "note" }, "这个项目的模块代码在共用玩法包里，工匠会把需要的文件原样复制进项目 code/ 再打包（行为不变）。"),
      h("p", { class: "note s" }, "这是一轮工匠任务，会出现在右边的对话里，可以随时停下；做完的图纸在“素材库 → 设计图纸”里。"),
      h("div", { class: "row mt" }, h("span", { class: "grow" }), h("button", { class: "btn", onclick: close }, "取消"),
        h("button", { class: "btn hot", onclick: async () => {
          const r = await api.post("/api/blueprint/save", { project: pv.id, module: m.id, conv: pv.chat.conv });
          if (r.error) return toast("⚠️", "没能开始", r.error);
          W.jobs[r.job] = pv.id; W.mine.add(r.job); close();
          toast("📐", "工匠开始画图纸", `「${m.name}」做完后会出现在图纸库`);
        } }, "开始封装"))].filter(Boolean));
  },
  render(wrap, o, bp) {
    const items = bp.blueprints || [], MODS = bp.modules || {};
    const ndocs = o.docs.reduce((n, p) => n + p.docs.length, 0);
    const side = h("div", { class: "libside" }), grid = h("div", { class: "libgrid bpgrid" });
    const search = h("input", { class: "field", placeholder: "按名称、简介、标签搜索", value: Blueprints.q, oninput: (e) => { Blueprints.q = e.target.value.trim().toLowerCase(); draw(); } });
    const draw = () => {
      const match = (b) => !Blueprints.q || JSON.stringify([b.name, b.summary, b.tags, b.source_title]).toLowerCase().includes(Blueprints.q);
      const pool = items.filter(match), shown = pool.filter((b) => !Blueprints.mod || b.module === Blueprints.mod);
      side.replaceChildren(h("button", { class: "libcat" + (Blueprints.mod ? "" : " on"), onclick: () => { Blueprints.mod = ""; draw(); } }, h("span", {}, "全部模块"), h("b", {}, pool.length)),
        ...Object.values(MODS).map((m) => { const c = pool.filter((b) => b.module === m.id).length; return h("button", { class: "libcat" + (Blueprints.mod === m.id ? " on" : "") + (c ? "" : " zero"), onclick: () => { Blueprints.mod = m.id; Sound.click(); draw(); } }, h("span", {}, `${m.icon} ${m.name}`), h("b", {}, c)); }));
      grid.replaceChildren(...(shown.length ? shown.map((b) => Blueprints.card(b, o, () => Library.load(wrap))) : [h("div", { class: "empty compact" }, h("div", {}, h("b", {}, items.length ? "没有找到图纸" : "图纸库还空着"),
        items.length ? "换个模块或搜索词" : "在项目的“模块”页里点“📐 保存为设计图纸”，工匠会把那个模块的功能封装成可复用的技术方案放到这里。"))]));
    };
    wrap.replaceChildren(
      h("div", { class: "phead" }, h("button", { class: "iconbtn back", title: "回货架", onclick: () => (location.hash = "#/") }, "←"),
        h("div", {}, h("h1", {}, "图纸库", h("small", {}, "Blueprints")), h("p", {}, `${items.length} 份设计图纸，所有项目共用。每份是从某个项目的模块里封装出来的功能、框架或系统：代码、文稿、接入步骤和验证方法都在里面，可以用到任何项目。`))),
      Library.tabsBar(wrap, "blueprints", o.items.length, ndocs),
      h("div", { class: "libbody" }, side, h("div", {}, h("div", { class: "toolbar" }, search), grid)));
    draw();
  },
  card(b, o, reload) {
    return h("div", { class: "bpcard", onclick: () => Blueprints.detail(b, o, reload) },
      h("div", { class: "bphd" }, h("span", { class: "bpicon" }, b.module_icon), h("div", { class: "grow" }, h("b", {}, b.name), h("span", {}, `${b.module_name} · v${b.version}`))),
      h("p", {}, b.summary),
      h("div", { class: "bptags" }, h("span", { class: "tag" }, b.platform === "web" ? "网页" : "Godot"), b.genre ? h("span", { class: "tag" }, b.genre) : null, (b.tags || []).slice(0, 3).map((t) => h("span", { class: "tag" }, t))),
      h("div", { class: "note s" }, `来自《${b.source_title}》 · ${b.files.length} 个文件${b.used_in?.length ? ` · 用在 ${b.used_in.length} 个项目` : ""} · ${b.updated}`));
  },
  async detail(b0, o, reload) {
    const b = await api.get(`/api/blueprints/${b0.id}`);
    if (b.error) return toast("⚠️", "打不开图纸", b.error);
    const { close, body } = Sheet.open(`📐 ${b.name}`, `${b.module_icon} ${b.module_name} · 来自《${b.source_title}》 · ${b.platform === "web" ? "网页" : "Godot"} · v${b.version}`);
    const to = h("select", { class: "field" }, o.projects.map((p) => h("option", { value: p.id, selected: p.id !== b.source && !b.used_in?.includes(p.id) && o.projects.find((x) => x.id !== b.source)?.id === p.id }, `${p.title} · ${p.id}`)));
    const readme = h("div", { class: "bpreadme" }); readme.innerHTML = md(b.readme || "（没有说明）");
    body.append(h("p", {}, b.summary),
      h("div", { class: "row bpuse" }, h("span", {}, "用到项目"), to, h("button", { class: "btn hot", onclick: async () => {
        const r = await api.post("/api/blueprint/apply", { project: to.value, id: b.id });
        if (r.error) return toast("⚠️", "没能开始", r.error);
        W.jobs[r.job] = to.value; W.mine.add(r.job); close();
        toast("📐", "工匠开始按图纸接入", "在项目的对话里能看到过程"); location.hash = `#/p/${to.value}/modules/${b.module}`;
      } }, "按图纸接入")),
      h("p", { class: "note s" }, "接入是一轮工匠任务：把图纸的文件放进项目，按步骤接进游戏，重建并验收；不会覆盖项目里内容不同的同名文件。"),
      readme,
      b.steps?.length ? h("div", {}, h("div", { class: "grouph" }, "接入步骤"), h("ol", { class: "bplist" }, b.steps.map((s) => h("li", {}, s)))) : null,
      b.checks?.length ? h("div", {}, h("div", { class: "grouph" }, "怎么验证"), h("ul", { class: "bplist" }, b.checks.map((s) => h("li", {}, s)))) : null,
      Object.keys(b.params || {}).length ? h("div", {}, h("div", { class: "grouph" }, "参数"), h("pre", { class: "codeview" }, JSON.stringify(b.params, null, 1))) : null,
      h("div", {}, h("div", { class: "grouph" }, `文件 · ${b.files.length}`), h("div", { class: "codelist" }, b.files.map((f) => h("a", { class: "codefile", href: b.file_urls[f], target: "_blank" }, h("span", {}, "📄"), h("code", {}, f))))),
      h("div", { class: "row mt" }, h("span", { class: "note s grow" }, b.used_in?.length ? `用在：${b.used_in.join("、")}` : "还没用到别的项目"),
        h("button", { class: "btn small ghost", onclick: async () => { if (!confirm(`把「${b.name}」移出图纸库？会放进回收站，不会删掉。`)) return; await api.post("/api/blueprint/remove", { id: b.id }); close(); reload(); } }, "移出图纸库")));
  },
};
