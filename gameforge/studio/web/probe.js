/* 游戏工坊 Studio — 🔭 AIGC 探针. Loaded after app.js and uses its helpers (h, api, toast, Sound, Sheet).
   Drop a link or a keyword → a scored card; browse the probe library (kind, 纯代码, status); read the weekly brief,
   tick what to dig into, and send a card to the case-study flow. Data and scoring live in forge/probe.py. */

const Probe = {
  tab: "cards", cat: "", status: "", q: "",
  GRADE: { A: "值得深挖", B: "值得看", C: "先放着" },
  el() {
    const wrap = h("div", { class: "view libview probeview" }, h("div", { class: "empty compact" }, "正在打开探针库…"));
    Probe.load(wrap);
    return wrap;
  },
  async load(wrap) {
    let o;
    try {
      const r = await fetch("/api/probe", { cache: "no-store" });
      o = await r.json().catch(() => null);
      if (!r.ok || !o) throw new Error(Probe.why(r.status, o));
    } catch (e) {
      return wrap.replaceChildren(h("div", { class: "empty" }, h("b", {}, "探针库读取失败"), h("p", {}, e.message || String(e))));
    }
    Probe.o = o;
    Probe.wrap = wrap;
    Probe.draw();
    Probe.enrichWatch();
  },
  /* play links + 中文概要 are filled in the background after a scan or a dropped link; cards from before that
     feature are filled once per visit. Poll while the server says it is working, then redraw. */
  async enrichWatch() {
    const o = Probe.o;
    clearTimeout(Probe._poll);
    if (!o.enrich) return;
    const need = o.items.filter((c) => c.status !== "放弃" && (!c.play_checked || !c.summary_src || c.summary_src === "rule"));
    const last = o.enrich.last;                   // keep going in batches while the last batch got somewhere
    if (!o.enrich.running && need.length && (Probe._runs || 0) < 12 && (!Probe._runs || (last && last.progress))) {
      Probe._runs = (Probe._runs || 0) + 1;
      const r = await api.post("/api/probe/enrich", {});
      if (r && r.running) o.enrich.running = true;
    }
    if (o.enrich.running && location.hash.startsWith("#/probe")) {
      Probe._poll = setTimeout(async () => {
        const n = await fetch("/api/probe", { cache: "no-store" }).then((r) => r.json()).catch(() => null);
        if (!n || n.error) return;
        const changed = JSON.stringify(n.items.map((c) => [c.summary, c.play])) !== JSON.stringify(o.items.map((c) => [c.summary, c.play]));
        Probe.o = n;
        if (changed && !document.querySelector(".sheet")) Probe.draw(); else Probe.badge();
        Probe.enrichWatch();
      }, 6000);
    }
    Probe.badge();
  },
  badge() {
    const b = Probe.wrap && Probe.wrap.querySelector(".penrich");
    if (b) b.textContent = Probe.o.enrich && Probe.o.enrich.running ? "⏳ 正在找试玩链接、写中文概要…" : "";
  },
  plays(c) { return (c.play || []).filter((p) => !p.home); },
  reload() { return Probe.load(Probe.wrap); },
  why(status, body) {                           // turn a failed read into something the user can act on
    if (status === 404) return "面板后台还是更新前启动的旧版本，没有探针接口。新版本会自动重启并刷新页面；如果页面底部提示“最后一次需要手动重启”，按提示操作一次即可。";
    if (body && body.error) return "后台报错：" + body.error;
    return status ? `后台返回 ${status}，请看运行面板的终端窗口里的输出。` : "连不上面板后台：如果刚更新过，几秒后会自动恢复；否则请确认运行面板的窗口还开着。";
  },

  /* ---------------------------------------------------------------- page */
  draw() {
    const o = Probe.o, wrap = Probe.wrap;
    const learned = (o.count["已拆解"] || 0) + (o.count["已转化"] || 0);
    wrap.replaceChildren(
      h("div", { class: "phead" }, h("button", { class: "iconbtn back", title: "回货架", onclick: () => (location.hash = "#/") }, "←"),
        h("div", {}, h("h1", {}, "AIGC 探针", h("small", {}, "Probe")),
          h("p", {}, "在社区发现优秀的 AIGC 作品、方法论和开源工具，自动打分入库。纯代码建模、动画、特效，以及大模型做出的网页作品优先。")),
        h("div", { class: "acts" },
          h("button", { class: "btn", title: "按工坊当前的缺口，搜 GitHub 新仓库和 Hacker News 近 7 天的帖子", onclick: (e) => Probe.scan(e.currentTarget) }, "🔭 扫一遍"),
          h("button", { class: "btn", title: "把近 7 天「待看」的高分条目整理成一份周报", onclick: (e) => Probe.makeBrief(e.currentTarget) }, "📰 生成周报"))),
      Probe.stats(o, learned), h("div", { class: "note s penrich" }),
      Probe.dropBar(),
      h("div", { class: "tabs libtabs" }, [["cards", "探针库", o.items.length], ["briefs", "周报", o.briefs.length]].map(([k, n, c]) =>
        h("button", { class: Probe.tab === k ? "on" : "", onclick: () => { Probe.tab = k; Sound.click(); Probe.draw(); } }, n, h("span", { class: "n" }, c)))),
      Probe.tab === "briefs" ? Probe.briefsView() : Probe.cardsView());
  },
  stats(o, learned) {
    const cell = (n, t, cls) => h("div", { class: "pstat" + (cls ? " " + cls : "") }, h("b", {}, n), h("span", {}, t));
    return h("div", { class: "pstats" },
      cell(o.items.length, "在库"), cell(o.code_native, "纯代码", "hot"), cell(o.count["待看"] || 0, "待看"),
      cell(o.count["待深挖"] || 0, "待深挖"), cell(o.count["拆解中"] || 0, "拆解中"), cell(learned, "已学到", learned ? "win" : ""));
  },
  dropBar() {
    const ref = h("input", { class: "field grow", placeholder: "贴一个链接（GitHub、Hacker News、任意网页），或输入关键词", onkeydown: (e) => { if (e.key === "Enter") go(); } });
    const note = h("input", { class: "field", placeholder: "它哪里打动你？（可选）", onkeydown: (e) => { if (e.key === "Enter") go(); } });
    const btn = h("button", { class: "btn hot" }, "探一下");
    const go = async () => {
      const v = ref.value.trim();
      if (!v) return ref.focus();
      btn.disabled = true; btn.classList.add("busy"); btn.textContent = /^https?:\/\//.test(v) ? "抓取中…" : "搜索中…";
      const r = await api.post("/api/probe/add", { ref: v, note: note.value.trim() }).catch((e) => ({ error: String(e) }));
      btn.disabled = false; btn.classList.remove("busy"); btn.textContent = "探一下";
      if (r.error) return toast("⚠️", "没探到", r.error);
      ref.value = ""; note.value = "";
      if (r.card) {
        Sound.stamp();
        toast("🔭", `${r.card.id} 入库 · ${r.card.grade} ${r.card.total} 分`, r.card.title);
        await Probe.reload();
        Probe.detail(Probe.o.items.find((c) => c.id === r.card.id) || r.card, true);
      } else {
        Sound.chord(67);
        toast("🔭", `「${v}」找到 ${r.scan.found} 条`, (r.scan.errors || []).length ? "有信源没连上：" + r.scan.errors[0] : "按分数排在探针库里");
        Probe.q = ""; Probe.tab = "cards"; await Probe.reload();
      }
    };
    btn.onclick = go;
    return h("div", { class: "pdrop" }, ref, note, btn);
  },

  /* ---------------------------------------------------------------- cards */
  cardsView() {
    const o = Probe.o;
    const search = h("input", { class: "field", placeholder: "搜标题、亮点、备注", value: Probe.q, oninput: (e) => { Probe.q = e.target.value.toLowerCase(); fill(); } });
    const side = h("div", { class: "libside" }), grid = h("div", { class: "pgrid" });
    const match = (c) => !Probe.q || (c.title + " " + c.highlight + " " + (c.note || "") + " " + c.url).toLowerCase().includes(Probe.q);
    const cats = [["", "全部"], ["code", "★ 纯代码"], ...Object.entries(o.kinds)];
    const inCat = (c, k) => !k || (k === "code" ? c.code_native : c.kind === k);
    const fill = () => {
      const pool = o.items.filter(match);
      side.replaceChildren(
        h("div", { class: "pside-h" }, "类别"),
        ...cats.map(([k, n]) => h("button", { class: "libcat" + (Probe.cat === k ? " on" : "") + (k === "code" ? " code" : ""), onclick: () => { Probe.cat = k; Sound.click(); fill(); } },
          h("span", {}, n), h("b", {}, pool.filter((c) => inCat(c, k)).length))),
        h("div", { class: "pside-h" }, "状态"),
        ...[["", "全部"], ...o.statuses.map((s) => [s, s])].map(([k, n]) => {
          const cnt = pool.filter((c) => inCat(c, Probe.cat) && (!k || c.status === k)).length;
          return h("button", { class: "libcat" + (Probe.status === k ? " on" : "") + (cnt ? "" : " zero"), onclick: () => { Probe.status = k; Sound.click(); fill(); } }, h("span", {}, n), h("b", {}, cnt));
        }));
      const shown = pool.filter((c) => inCat(c, Probe.cat) && (!Probe.status || c.status === Probe.status));
      grid.replaceChildren(...(shown.length ? shown.map((c) => Probe.card(c)) :
        [h("div", { class: "empty compact" }, h("div", {}, h("b", {}, o.items.length ? "这一类还没有条目" : "探针库还空着"),
          o.items.length ? "换个类别、状态或搜索词看看" : "在上面贴一个你看到的好案例，或点「🔭 扫一遍」让工坊按缺口去 GitHub 和 Hacker News 找。"))]));
    };
    fill();
    return h("div", { class: "libbody" }, side, h("div", {}, h("div", { class: "toolbar" }, search,
      h("span", { class: "note s" }, o.gaps.length ? "当前缺口：" + o.gaps.join("、") : "")), grid));
  },
  sub(c) { return (c.subtypes || []).map((s) => Probe.o.subtypes[s] || s).join(" / "); },
  card(c) {
    const sig = c.signals || {};
    return h("div", { role: "button", tabindex: 0, onkeydown: (e) => { if (e.key === "Enter") Probe.detail(c); }, class: "pcard g" + c.grade + (c.code_native ? " code" : ""), onclick: () => Probe.detail(c) },
      h("div", { class: "pcard-top" }, h("span", { class: "pgrade g" + c.grade, title: Probe.GRADE[c.grade] }, c.grade), h("b", { class: "ptotal" }, c.total),
        h("span", { class: "tag pstatus s-" + c.status }, c.status)),
      h("div", { class: "t" }, c.title),
      h("div", { class: "tagrow" }, h("span", { class: "tag" }, c.kind_cn), c.code_native ? h("span", { class: "tag code" }, "纯代码" + (Probe.sub(c) ? " · " + Probe.sub(c) : "")) : null,
        (c.llm || []).length ? h("span", { class: "tag llm" }, c.llm.join("/")) : null),
      h("p", { class: "phl" }, c.summary && c.summary_src !== "rule" ? c.summary : c.highlight.replace(/^\[[^\]]*\]\s*/, "")),
      Probe.plays(c).length ? h("a", { class: "pplay", href: Probe.plays(c)[0].url, target: "_blank", rel: "noopener", title: Probe.plays(c)[0].url,
        onclick: (e) => e.stopPropagation() }, "▶ 试玩 · " + Probe.plays(c)[0].label) : null,
      h("small", { class: "note s" }, [sig.stars ? `${sig.stars}★` : "", sig.hn_points ? `HN ${sig.hn_points}` : "", c.license, c.id].filter(Boolean).join(" · ")));
  },
  detail(c, fresh) {
    const o = Probe.o;
    const { close, body } = Sheet.open(`${c.id} · ${c.title}`, `${c.kind_cn}${c.code_native ? " · 纯代码 " + Probe.sub(c) : ""}${(c.llm || []).length ? " · " + c.llm.join("/") : ""} · ${Probe.GRADE[c.grade]}`);
    const hl = h("textarea", { class: "field", rows: 2, placeholder: "一句话亮点：它具体好在哪里" }, c.highlight);
    const sum = h("textarea", { class: "field", rows: 4, placeholder: "一段话概要：它是什么、做出来什么样、用什么技术、能不能直接试玩" }, c.summary || "");
    const playIn = h("input", { class: "field", placeholder: "补一个试玩链接（可选，https://…）" });
    const status = h("select", { class: "field" }, o.statuses.map((s) => h("option", { value: s, selected: s === c.status }, s)));
    const note = h("input", { class: "field", placeholder: "补一句备注（会追加）" });
    const sliders = {};
    const bars = Object.entries(o.dims).map(([k, n]) => {
      const v = (c.manual || {})[k] ?? c.scores[k];
      const inp = h("input", { type: "range", min: 0, max: 5, step: 0.5, value: v, oninput: (e) => { val.textContent = e.target.value; sliders[k] = +e.target.value; } });
      const val = h("b", {}, v);
      return h("div", { class: "pscore" + (k in (c.manual || {}) ? " manual" : "") }, h("span", {}, n), inp, val, h("small", { class: "note s" }, (k in (c.manual || {}) ? "人工 · " : "") + (c.why[k] || "")));
    });
    const save = async (extra = {}) => {
      const r = await api.post("/api/probe/update", { id: c.id, status: status.value !== c.status ? status.value : undefined,
        highlight: hl.value.trim() !== c.highlight ? hl.value.trim() : undefined, note: note.value.trim() || undefined,
        summary: sum.value.trim() && sum.value.trim() !== (c.summary || "") ? sum.value.trim() : undefined, play_url: playIn.value.trim() || undefined,
        scores: Object.keys(sliders).length ? sliders : undefined, ...extra });
      if (r.error) return toast("⚠️", "没能保存", r.error);
      return r.card;
    };
    body.append(
      h("div", { class: "pdetail" },
        h("div", { class: "pbig g" + c.grade }, h("span", {}, c.grade), h("b", {}, c.total), h("small", {}, "/ 100")),
        h("div", { class: "pmeta" },
          h("a", { href: c.url, target: "_blank", rel: "noopener" }, c.url),
          Probe.plays(c).length ? h("div", { class: "pplays" }, Probe.plays(c).map((p) =>
            h("a", { class: "pplay", href: p.url, target: "_blank", rel: "noopener", title: p.url + "（来自" + p.src + "）" }, "▶ 试玩 · " + p.label))) :
            h("div", { class: "note s" }, c.play_checked ? "没找到能直接试玩的地方" + ((c.play || []).some((p) => p.home) ? "，项目主页：" : "") : "试玩链接查找中…",
              (c.play || []).filter((p) => p.home).map((p) => h("a", { href: p.url, target: "_blank", rel: "noopener" }, p.url))),
          h("div", { class: "note s" }, `许可证 ${c.license} · 来源 ${({ github: "GitHub", hn: "Hacker News", link: "链接" })[c.source] || c.source}` +
            (c.gaps.length ? ` · 命中 ${c.gaps.join("、")}` : "") + (c.case ? " · 案例目录 " + c.case : "")),
          c.note ? h("div", { class: "note s" }, "备注：" + c.note) : null,
          fresh ? h("div", { class: "note s hint" }, "分数是按公开信息（星数、热度、简介、许可证）估的。看过作品后，拖动滑块改分、写一句亮点，保存后会标「人工」。") : null)),
      h("div", { class: "psum" }, h("b", {}, "它是做什么的"), h("p", {}, c.summary || "概要生成中…"),
        c.summary_src === "rule" ? h("small", { class: "note s" }, "这段是按公开信息拼的，中文概要正在后台生成；也可以在下面自己写。") : null),
      h("div", { class: "pscores" }, bars),
      h("div", { class: "libform pform" }, h("label", {}, "概要"), sum, h("label", {}, "亮点"), hl, h("label", {}, "试玩"), playIn,
        h("label", {}, "状态"), status, h("label", {}, "备注"), note),
      h("div", { class: "row end pacts" },
        h("button", { class: "btn small ghost", onclick: async () => { const r = await save({ status: "放弃" }); if (r) { toast("🗂", `${c.id} 放弃`, "不会再出现在周报里"); close(); Probe.reload(); } } }, "放弃"),
        h("button", { class: "btn small", onclick: async () => { const r = await save({ status: "待深挖" }); if (r) { Sound.chime(); toast("📌", `${c.id} 标为待深挖`, c.title); close(); Probe.reload(); } } }, "📌 待深挖"),
        h("button", { class: "btn small", onclick: async () => { const r = await save(); if (r) { Sound.click(); toast("💾", "已保存", `${r.grade} ${r.total} 分`); close(); Probe.reload(); } } }, "保存"),
        h("button", { class: "btn small hot", title: "建案例研究目录：许可证结论 + 拆解报告骨架", onclick: async () => { await save(); Probe.convert(c, close); } }, "🧪 转案例研究")));
  },
  async convert(c, close) {
    const r = await api.post("/api/probe/convert", { id: c.id, hook: "" });
    if (r.error) return toast("⚠️", "没能转", r.error);
    Sound.fanfare();
    toast("🧪", `${c.id} 进入拆解`, `${r.case_json.license_verdict} · 报告骨架在 ${r.report}`);
    close?.();
    Probe.reload();
  },

  /* ---------------------------------------------------------------- briefs */
  briefsView() {
    const o = Probe.o, byId = Object.fromEntries(o.items.map((c) => [c.id, c]));
    if (!o.briefs.length) return h("div", { class: "empty compact" }, h("div", {}, h("b", {}, "还没有周报"), "点右上角「📰 生成周报」，把近 7 天待看的高分条目整理出来，勾选想深挖的。"));
    const b = o.briefs.find((x) => x.name === Probe.brief) || o.briefs[0];
    const ticked = new Set(b.items.filter((i) => i.ticked).map((i) => i.id));
    const picks = h("div", { class: "pbrief" });
    const sections = [];
    let cur = null;
    for (const line of b.text.split("\n")) {
      const sec = line.match(/^## (.+)/), item = line.match(/^- \[[ xX]\] \*\*(P\d+)\*\*/);
      if (sec) { cur = { name: sec[1], ids: [] }; sections.push(cur); }
      else if (item && cur) cur.ids.push(item[1]);
    }
    const row = (id) => {
      const c = byId[id];
      if (!c) return null;
      const cb = h("input", { type: "checkbox", checked: ticked.has(id), disabled: c.status !== "待看", onchange: (e) => (e.target.checked ? ticked.add(id) : ticked.delete(id)) });
      return h("label", { class: "pbrow" + (c.status !== "待看" ? " done" : "") }, cb,
        h("span", { class: "pgrade g" + c.grade }, c.grade), h("b", { class: "ptotal" }, c.total),
        h("div", { class: "pbtext" }, h("a", { href: "#", onclick: (e) => { e.preventDefault(); Probe.detail(c); } }, c.title),
          h("small", { class: "note s" }, `${c.kind_cn}${c.code_native ? " · 纯代码 " + Probe.sub(c) : ""} · ${c.highlight.replace(/^\[[^\]]*\]\s*/, "")}`)),
        c.status !== "待看" ? h("span", { class: "tag pstatus s-" + c.status }, c.status) : null);
    };
    picks.append(...sections.map((s) => h("div", {}, h("div", { class: "grouph" }, s.name), ...s.ids.map(row))));
    const act = async (convert) => {
      const ids = [...ticked].filter((id) => byId[id]?.status === "待看");
      if (!ids.length) return toast("📰", "还没勾选", "勾上想深挖的条目");
      const r = await api.post("/api/probe/pick", { ids });
      if (r.error) return toast("⚠️", "没能标记", r.error);
      if (convert) { for (const id of ids) await api.post("/api/probe/convert", { id }); Sound.fanfare(); toast("🧪", `${ids.length} 条进入拆解`, ids.join("、")); }
      else { Sound.chord(64); toast("📌", `${ids.length} 条标为待深挖`, ids.join("、")); }
      Probe.reload();
    };
    return h("div", { class: "libbody" },
      h("div", { class: "libside" }, h("div", { class: "pside-h" }, "周报"),
        ...o.briefs.map((x) => h("button", { class: "libcat" + (x.name === b.name ? " on" : ""), onclick: () => { Probe.brief = x.name; Sound.click(); Probe.draw(); } }, h("span", {}, x.name), h("b", {}, x.items.length)))),
      h("div", {}, h("div", { class: "toolbar" }, h("span", { class: "note s" }, `${b.name} · ${b.items.length} 条 · 勾选后：`),
        h("button", { class: "btn small", onclick: () => act(false) }, "📌 标为待深挖"),
        h("button", { class: "btn small hot", onclick: () => act(true) }, "🧪 直接转案例研究")), picks));
  },
  async scan(btn) {
    btn.disabled = true; btn.classList.add("busy"); btn.textContent = "🔭 扫描中…（约 1 分钟）";
    const r = await api.post("/api/probe/scan", { days: 7 }).catch((e) => ({ error: String(e) }));
    btn.disabled = false; btn.classList.remove("busy"); btn.textContent = "🔭 扫一遍";
    if (r.error) return toast("⚠️", "扫描失败", r.error);
    const top = r.scan.top?.[0];
    Sound.chord(67);
    toast("🔭", `扫到 ${r.scan.found} 条`, top ? `最高：${top.title}（${top.grade} ${top.total}）` : (r.scan.errors[0] || ""));
    if (r.scan.errors?.length) toast("⚠️", "有信源没连上", r.scan.errors.slice(0, 2).join("；"));
    Probe.tab = "cards"; Probe.reload();
  },
  async makeBrief(btn) {
    btn.disabled = true;
    const r = await api.post("/api/probe/brief", { days: 7 });
    btn.disabled = false;
    if (r.error) return toast("⚠️", "没能生成周报", r.error);
    Sound.chime();
    toast("📰", "周报好了", `${r.brief.count} 条 · ${r.brief.path}`);
    Probe.tab = "briefs"; Probe.brief = null; Probe.reload();
  },
};
