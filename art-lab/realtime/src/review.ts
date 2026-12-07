interface VariantMetrics {
  file?: string;
  view?: string;
  fps?: number;
  uncapped_frame_ms_p50?: number;
  uncapped_frame_ms_p95?: number;
  frame_ms_p50?: number;
  frame_ms_p95?: number;
  gpu_ms_p50?: number;
  gpu_ms_p95?: number;
  draw_calls?: number;
  triangles?: number;
  textures?: number;
  vsync_capped?: boolean;
}

interface VariantItem {
  id: string;
  exp: string;
  name: string;
  family: string;
  verdict: string;
  vramMb: number;
  downloadMb: number;
  adOneLiner: string;
  pros: string[];
  cons: string[];
  defaultCam: string;
  defaultLight: string;
  readmeUrl: string;
  liveUrl: string;
  heroUrl: string;
  images: Array<{ name: string; label: string; engine: string; url: string; metrics: VariantMetrics | null }>;
  videos: Array<{ name: string; label: string; url: string; sizeMb: number }>;
  metrics: VariantMetrics[];
  perfSummary: {
    minFps?: number;
    maxFps?: number;
    worstUncappedP95?: number;
    worstGpuP95?: number;
    maxCalls?: number;
    maxTris?: number;
    maxTrisLabel?: string;
  };
}

interface PortalManifest {
  generatedAt: string;
  hardware: string;
  boards: Array<{ id: string; title: string; desc: string; url: string }>;
  variants: VariantItem[];
  comparePresets: Array<{ id: string; group: string; title: string; items: Array<{ label: string; url: string }> }>;
  reports: Array<{ id: string; title: string; url: string }>;
}

const TABS = [
  { id: "round2", label: "Round 2 · 统一城市切片" },
  { id: "overview", label: "Round 1 总览与评审板" },
  { id: "compare", label: "同机位对照 (含拉杆)" },
  { id: "variants", label: "15 方案与视频库" },
  { id: "perf", label: "性能与资源矩阵" },
  { id: "live", label: "Live WebGL2 入口" },
  { id: "reports", label: "AD 评审报告" },
] as const;

type TabId = (typeof TABS)[number]["id"];

function esc(s: unknown): string {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function pillClass(verdict: string): string {
  if (verdict.startsWith("ADOPT")) return "pill pill-adopt";
  if (verdict.startsWith("HYBRID")) return "pill pill-hybrid";
  if (verdict.startsWith("PARTIAL")) return "pill pill-partial";
  return "pill pill-reject";
}

function renderSimpleMarkdown(md: string): string {
  const lines = md.split(/\r?\n/);
  const out: string[] = [];
  let inCode = false;
  let inTable = false;

  const inline = (t: string) =>
    esc(t)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>');

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith("```")) {
      if (inTable) { out.push("</tbody></table>"); inTable = false; }
      out.push(inCode ? "</pre>" : "<pre>");
      inCode = !inCode;
      continue;
    }
    if (inCode) {
      out.push(esc(line) + "\n");
      continue;
    }
    if (line.trim().startsWith("|") && line.includes("|")) {
      const cells = line.trim().slice(1, -1).split("|").map((c) => c.trim());
      if (cells.every((c) => /^[-:]+$/.test(c))) continue;
      if (!inTable) {
        inTable = true;
        out.push("<table><thead><tr>" + cells.map((c) => `<th>${inline(c)}</th>`).join("") + "</tr></thead><tbody>");
      } else {
        out.push("<tr>" + cells.map((c) => `<td>${inline(c)}</td>`).join("") + "</tr>");
      }
      continue;
    }
    if (inTable) {
      out.push("</tbody></table>");
      inTable = false;
    }
    if (line.startsWith("### ")) out.push(`<h3>${inline(line.slice(4))}</h3>`);
    else if (line.startsWith("## ")) out.push(`<h2>${inline(line.slice(3))}</h2>`);
    else if (line.startsWith("# ")) out.push(`<h1>${inline(line.slice(2))}</h1>`);
    else if (line.startsWith("> ")) out.push(`<blockquote>${inline(line.slice(2))}</blockquote>`);
    else if (line.startsWith("- ") || line.startsWith("* ")) out.push(`<p style="margin:4px 0 4px 16px;">• ${inline(line.slice(2))}</p>`);
    else if (/^\d+\.\s/.test(line)) out.push(`<p style="margin:4px 0 4px 16px;">${inline(line)}</p>`);
    else if (line.trim() === "---") out.push("<hr style='border:0;border-top:1px solid var(--border);margin:16px 0;'>");
    else if (line.trim() === "") out.push("");
    else out.push(`<p style="margin:8px 0;">${inline(line)}</p>`);
  }
  if (inTable) out.push("</tbody></table>");
  if (inCode) out.push("</pre>");
  return out.join("\n");
}

async function main() {
  const res = await fetch("/art-lab/review/round1/manifest.json");
  if (!res.ok) throw new Error(`Failed to load manifest.json: HTTP ${res.status}`);
  const manifest: PortalManifest = await res.json();

  const metaEl = document.getElementById("portal-meta")!;
  metaEl.textContent = `Round 2 统一三亚湾城市切片 (400m×300m) + Round 1 15 方案 · 评审门户`;

  const state = {
    tab: (new URLSearchParams(location.search).get("tab") as TabId) || "round2",
    compareId: manifest.comparePresets[0]?.id || "A_eye",
    compareMode: "side" as "side" | "wipe",
    wipeLeftIdx: 0,
    wipeRightIdx: 1,
    wipePct: 50,
    variantId: new URLSearchParams(location.search).get("v") || "A1",
    liveUrl: "/city.html?cam=walk_street&weather=noon",
    reportUrl: "/art-lab/review/round2/R2_AD_REVIEW_REPORT.md",
    perfSortKey: "id",
    perfSortAsc: true,
    perfFilterExp: "ALL",
  };

  // Lightbox setup
  const lb = document.getElementById("lightbox")!;
  const lbImg = document.getElementById("lb-img") as HTMLImageElement;
  const lbTitle = document.getElementById("lb-title")!;
  let lbScale = 1;
  let lbNative = false;

  function openLightbox(url: string, title: string) {
    lbScale = 1;
    lbNative = false;
    lbImg.classList.remove("native");
    lbImg.style.transform = "scale(1)";
    lbImg.src = url;
    lbTitle.textContent = title;
    lb.classList.add("open");
  }
  function closeLightbox() {
    lb.classList.remove("open");
  }
  document.getElementById("lb-close")!.onclick = closeLightbox;
  document.getElementById("lb-fit")!.onclick = () => {
    lbScale = 1;
    lbNative = false;
    lbImg.classList.remove("native");
    lbImg.style.transform = "scale(1)";
  };
  document.getElementById("lb-100")!.onclick = () => {
    lbScale = 1;
    lbNative = true;
    lbImg.classList.add("native");
    lbImg.style.transform = "scale(1)";
  };
  document.getElementById("lb-zoom-in")!.onclick = () => {
    lbScale = Math.min(4, lbScale + 0.25);
    lbImg.style.transform = `scale(${lbScale})`;
  };
  document.getElementById("lb-zoom-out")!.onclick = () => {
    lbScale = Math.max(0.25, lbScale - 0.25);
    lbImg.style.transform = `scale(${lbScale})`;
  };
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeLightbox();
  });

  const navTabsEl = document.getElementById("nav-tabs")!;
  const mainEl = document.getElementById("app-main")!;

  function bindLightboxTriggers() {
    mainEl.querySelectorAll<HTMLElement>("[data-lb-url]").forEach((el) => {
      el.onclick = () => openLightbox(el.dataset.lbUrl!, el.dataset.lbTitle || "Preview");
    });
  }

  function renderNav() {
    navTabsEl.innerHTML = TABS.map(
      (t) => `<button class="tab-btn ${state.tab === t.id ? "active" : ""}" data-tab="${t.id}">${esc(t.label)}</button>`
    ).join("");
    navTabsEl.querySelectorAll<HTMLButtonElement>("[data-tab]").forEach((btn) => {
      btn.onclick = () => {
        state.tab = btn.dataset.tab as TabId;
        renderNav();
        renderBody();
      };
    });
  }

  function renderOverview() {
    const boardsHtml = manifest.boards
      .map(
        (b) => `
      <div class="card">
        <div class="card-thumb" data-lb-url="${esc(b.url)}" data-lb-title="${esc(b.title)}">
          <img src="${esc(b.url)}" loading="lazy" />
          <div class="overlay-tl">HIGH-RES BOARD · CLICK TO ZOOM</div>
        </div>
        <div class="card-body">
          <div class="card-title">${esc(b.title)}</div>
          <div class="card-desc">${esc(b.desc)}</div>
        </div>
      </div>`
      )
      .join("");

    const variantsHtml = manifest.variants
      .map(
        (v) => `
      <div class="card">
        <div class="card-thumb" data-lb-url="${esc(v.heroUrl)}" data-lb-title="${esc(v.id + " · " + v.name)}">
          <img src="${esc(v.heroUrl)}" loading="lazy" />
          <div class="overlay-tl">${esc(v.id)} · GPU p95 ${v.perfSummary.worstGpuP95 ?? "-"}ms · ${v.downloadMb}MB</div>
          <div class="overlay-tr"><span class="${pillClass(v.verdict)}">${esc(v.verdict)}</span></div>
        </div>
        <div class="card-body">
          <div class="card-title"><span>${esc(v.id)} · ${esc(v.name)}</span><span style="font-size:11px;color:var(--muted)">${esc(v.family)}</span></div>
          <div class="card-desc">${esc(v.adOneLiner)}</div>
          <div class="card-actions">
            <button class="btn" data-open-variant="${esc(v.id)}">图库与视频 (${v.images.length}图 / ${v.videos.length}视频)</button>
            <button class="btn btn-primary" data-launch-live="${esc(v.liveUrl)}">Live WebGL2</button>
          </div>
        </div>
      </div>`
      )
      .join("");

    mainEl.innerHTML = `
      <div class="section-head">
        <div>
          <div class="section-title">Round 1 正式总评审板（9 张高清对照图）</div>
          <div class="section-sub">点击任意评审板可打开 100% 原分辨率缩放视图</div>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="btn btn-primary" id="btn-go-ad">阅读 AD 评审报告</button>
          <button class="btn" id="btn-go-unified">查看统一美术方向</button>
        </div>
      </div>
      <div class="grid-3" style="margin-bottom:28px;">${boardsHtml}</div>

      <div class="section-head">
        <div>
          <div class="section-title">15 套实验方案 AD (H1) 结论总览</div>
          <div class="section-sub">点击方案进入详情图库、视频播放与实时 WebGL2 场景</div>
        </div>
      </div>
      <div class="grid-3">${variantsHtml}</div>
    `;

    document.getElementById("btn-go-ad")!.onclick = () => {
      state.tab = "reports";
      state.reportUrl = manifest.reports[0].url;
      renderNav();
      renderBody();
    };
    document.getElementById("btn-go-unified")!.onclick = () => {
      state.tab = "reports";
      state.reportUrl = manifest.reports[1].url;
      renderNav();
      renderBody();
    };
    mainEl.querySelectorAll<HTMLButtonElement>("[data-open-variant]").forEach((b) => {
      b.onclick = () => {
        state.variantId = b.dataset.openVariant!;
        state.tab = "variants";
        renderNav();
        renderBody();
      };
    });
    mainEl.querySelectorAll<HTMLButtonElement>("[data-launch-live]").forEach((b) => {
      b.onclick = () => {
        state.liveUrl = b.dataset.launchLive!;
        state.tab = "live";
        renderNav();
        renderBody();
      };
    });
    bindLightboxTriggers();
  }

  function renderCompare() {
    const preset = manifest.comparePresets.find((p) => p.id === state.compareId) || manifest.comparePresets[0];
    if (state.wipeLeftIdx >= preset.items.length) state.wipeLeftIdx = 0;
    if (state.wipeRightIdx >= preset.items.length) state.wipeRightIdx = Math.min(1, preset.items.length - 1);

    const optionsHtml = manifest.comparePresets
      .map((p) => `<option value="${esc(p.id)}" ${p.id === preset.id ? "selected" : ""}>[${esc(p.group)}] ${esc(p.title)}</option>`)
      .join("");

    let bodyHtml = "";
    if (state.compareMode === "side") {
      bodyHtml = `
        <div class="grid-2">
          ${preset.items
            .map(
              (it) => `
            <div class="card">
              <div class="card-thumb" data-lb-url="${esc(it.url)}" data-lb-title="${esc(it.label)}">
                <img src="${esc(it.url)}" />
                <div class="overlay-tl">${esc(it.label)}</div>
              </div>
            </div>`
            )
            .join("")}
        </div>`;
    } else {
      const leftItem = preset.items[state.wipeLeftIdx];
      const rightItem = preset.items[state.wipeRightIdx];
      const itemOpts = (selIdx: number) =>
        preset.items.map((it, idx) => `<option value="${idx}" ${idx === selIdx ? "selected" : ""}>${esc(it.label)}</option>`).join("");
      bodyHtml = `
        <div style="display:flex;gap:12px;margin-bottom:12px;flex-wrap:wrap;align-items:center;">
          <label>左侧图像: <select id="wipe-left-sel">${itemOpts(state.wipeLeftIdx)}</select></label>
          <label>右侧图像: <select id="wipe-right-sel">${itemOpts(state.wipeRightIdx)}</select></label>
          <span style="font-size:12px;color:var(--muted)">拖动中间蓝色滑杆进行同机位逐像素对比</span>
        </div>
        <div class="wipe-wrap" id="wipe-wrap">
          <img src="${esc(rightItem.url)}" />
          <div class="wipe-top" id="wipe-top" style="clip-path: inset(0 ${100 - state.wipePct}% 0 0);">
            <img src="${esc(leftItem.url)}" />
          </div>
          <div class="wipe-handle" id="wipe-handle" style="left:${state.wipePct}%;">
            <div class="wipe-knob">↔</div>
          </div>
          <div class="wipe-label left">${esc(leftItem.label)}</div>
          <div class="wipe-label right">${esc(rightItem.label)}</div>
        </div>`;
    }

    mainEl.innerHTML = `
      <div class="toolbar">
        <label style="font-size:13px;font-weight:600;">同机位对照组：
          <select id="cmp-preset-sel">${optionsHtml}</select>
        </label>
        <button class="btn ${state.compareMode === "side" ? "btn-primary" : ""}" id="cmp-side">并排全览</button>
        <button class="btn ${state.compareMode === "wipe" ? "btn-primary" : ""}" id="cmp-wipe">左右拉杆像素擦除</button>
      </div>
      ${bodyHtml}
    `;

    (document.getElementById("cmp-preset-sel") as HTMLSelectElement).onchange = (e) => {
      state.compareId = (e.target as HTMLSelectElement).value;
      state.wipeLeftIdx = 0;
      state.wipeRightIdx = 1;
      renderBody();
    };
    document.getElementById("cmp-side")!.onclick = () => { state.compareMode = "side"; renderBody(); };
    document.getElementById("cmp-wipe")!.onclick = () => { state.compareMode = "wipe"; renderBody(); };

    if (state.compareMode === "wipe") {
      (document.getElementById("wipe-left-sel") as HTMLSelectElement).onchange = (e) => {
        state.wipeLeftIdx = Number((e.target as HTMLSelectElement).value);
        renderBody();
      };
      (document.getElementById("wipe-right-sel") as HTMLSelectElement).onchange = (e) => {
        state.wipeRightIdx = Number((e.target as HTMLSelectElement).value);
        renderBody();
      };
      const wrap = document.getElementById("wipe-wrap")!;
      const top = document.getElementById("wipe-top")!;
      const handle = document.getElementById("wipe-handle")!;
      let dragging = false;
      const updateAt = (clientX: number) => {
        const rect = wrap.getBoundingClientRect();
        const pct = Math.max(0, Math.min(100, ((clientX - rect.left) / rect.width) * 100));
        state.wipePct = pct;
        top.style.clipPath = `inset(0 ${100 - pct}% 0 0)`;
        handle.style.left = `${pct}%`;
      };
      wrap.onpointerdown = (e) => { dragging = true; wrap.setPointerCapture(e.pointerId); updateAt(e.clientX); };
      wrap.onpointermove = (e) => { if (dragging) updateAt(e.clientX); };
      wrap.onpointerup = () => { dragging = false; };
    }
    bindLightboxTriggers();
  }

  function renderVariants() {
    const v = manifest.variants.find((x) => x.id === state.variantId) || manifest.variants[0];
    const pillsHtml = manifest.variants
      .map(
        (item) => `
      <button class="v-chip ${item.id === v.id ? "active" : ""}" data-vid="${esc(item.id)}">
        <span>${esc(item.id)}</span>
        <span class="${pillClass(item.verdict)}" style="font-size:10px;padding:1px 5px;">${esc(item.verdict.split(" ")[0])}</span>
      </button>`
      )
      .join("");

    const imgsHtml = v.images
      .map((im) => {
        const m = im.metrics;
        const mBadge = m && m.fps !== undefined
          ? ` · ${m.fps}fps · GPU p95 ${m.gpu_ms_p95 ?? "-"}ms · ${m.draw_calls} calls`
          : "";
        return `
        <div class="card">
          <div class="card-thumb" data-lb-url="${esc(im.url)}" data-lb-title="${esc(v.id + " · " + im.label)}">
            <img src="${esc(im.url)}" loading="lazy" />
            <div class="overlay-tl">${esc(im.engine.toUpperCase())}${esc(mBadge)}</div>
          </div>
          <div class="card-body">
            <div class="card-title">${esc(im.name)}</div>
          </div>
        </div>`;
      })
      .join("");

    const vidsHtml = v.videos
      .map(
        (vid) => `
      <div class="card">
        <div style="padding:10px 10px 0;">
          <video controls preload="metadata" src="${esc(vid.url)}"></video>
        </div>
        <div class="card-body">
          <div class="card-title"><span>${esc(vid.name)}</span><span style="font-size:11.5px;color:var(--muted)">${vid.sizeMb} MB</span></div>
        </div>
      </div>`
      )
      .join("");

    mainEl.innerHTML = `
      <div class="variant-pills">${pillsHtml}</div>
      <div class="card" style="padding:16px 20px;margin-bottom:18px;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px;">
          <div>
            <div style="font-size:19px;font-weight:700;display:flex;align-items:center;gap:10px;">
              <span>${esc(v.id)} · ${esc(v.name)}</span>
              <span class="${pillClass(v.verdict)}">${esc(v.verdict)}</span>
            </div>
            <div style="font-size:13px;color:var(--muted);margin-top:6px;">${esc(v.adOneLiner)}</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn" id="v-read-readme">查看方案 README</button>
            <button class="btn btn-primary" id="v-open-live">进入 Live WebGL2</button>
          </div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:14px;font-size:12.5px;">
          <div style="background:var(--panel-2);padding:10px 12px;border-radius:6px;">
            <strong style="color:var(--green)">优点 / 保留项</strong>
            ${v.pros.map((p) => `<div style="margin-top:4px;">• ${esc(p)}</div>`).join("")}
          </div>
          <div style="background:var(--panel-2);padding:10px 12px;border-radius:6px;">
            <strong style="color:var(--red)">缺陷 / 淘汰或整改项</strong>
            ${v.cons.map((c) => `<div style="margin-top:4px;">• ${esc(c)}</div>`).join("")}
          </div>
          <div style="background:var(--panel-2);padding:10px 12px;border-radius:6px;">
            <strong>实测成本区间</strong>
            <div style="margin-top:4px;">FPS: ${v.perfSummary.minFps ?? "-"}–${v.perfSummary.maxFps ?? "-"}</div>
            <div>最坏 Uncapped p95: <span class="${(v.perfSummary.worstUncappedP95 ?? 0) > 16.7 ? "warn" : "ok"}">${v.perfSummary.worstUncappedP95 ?? "-"} ms</span></div>
            <div>最坏 GPU p95: <span class="${(v.perfSummary.worstGpuP95 ?? 0) > 12.0 ? "warn" : "ok"}">${v.perfSummary.worstGpuP95 ?? "-"} ms</span></div>
            <div>Max Calls / Tris: ${v.perfSummary.maxCalls ?? "-"} / ${esc(v.perfSummary.maxTrisLabel ?? "-")}</div>
            <div>VRAM / 下载: ${v.vramMb} MB / ${v.downloadMb} MB</div>
          </div>
        </div>
      </div>

      <div class="section-head"><div class="section-title">动态录像播放（${v.videos.length} 段）</div></div>
      <div class="grid-2" style="margin-bottom:22px;">${vidsHtml || "<div class='card-desc'>无录像</div>"}</div>

      <div class="section-head"><div class="section-title">全机位渲染静帧（${v.images.length} 张 · 点击放大）</div></div>
      <div class="grid-3">${imgsHtml}</div>
    `;

    mainEl.querySelectorAll<HTMLButtonElement>("[data-vid]").forEach((b) => {
      b.onclick = () => { state.variantId = b.dataset.vid!; renderBody(); };
    });
    document.getElementById("v-read-readme")!.onclick = () => {
      state.reportUrl = v.readmeUrl;
      state.tab = "reports";
      renderNav();
      renderBody();
    };
    document.getElementById("v-open-live")!.onclick = () => {
      state.liveUrl = v.liveUrl;
      state.tab = "live";
      renderNav();
      renderBody();
    };
    bindLightboxTriggers();
  }

  function renderPerf() {
    const flatRows: Array<{
      id: string; exp: string; verdict: string; view: string; fps: number;
      p50: number; p95: number; gp50: number; gp95: number; calls: number; tris: number; tex: number;
    }> = [];

    for (const v of manifest.variants) {
      if (state.perfFilterExp !== "ALL" && v.exp !== state.perfFilterExp) continue;
      for (const m of v.metrics) {
        if (m.fps === undefined) continue;
        flatRows.push({
          id: v.id,
          exp: v.exp,
          verdict: v.verdict,
          view: m.view || "-",
          fps: m.fps ?? 0,
          p50: m.uncapped_frame_ms_p50 ?? m.frame_ms_p50 ?? 0,
          p95: m.uncapped_frame_ms_p95 ?? m.frame_ms_p95 ?? 0,
          gp50: m.gpu_ms_p50 ?? 0,
          gp95: m.gpu_ms_p95 ?? 0,
          calls: m.draw_calls ?? 0,
          tris: m.triangles ?? 0,
          tex: m.textures ?? 0,
        });
      }
    }

    flatRows.sort((a, b) => {
      const k = state.perfSortKey as keyof typeof a;
      const av = a[k];
      const bv = b[k];
      const cmp = typeof av === "number" && typeof bv === "number" ? av - bv : String(av).localeCompare(String(bv));
      return state.perfSortAsc ? cmp : -cmp;
    });

    const th = (key: string, label: string, right = false) =>
      `<th style="${right ? "text-align:right" : ""}" data-sort="${key}">${esc(label)} ${state.perfSortKey === key ? (state.perfSortAsc ? "▲" : "▼") : ""}</th>`;

    mainEl.innerHTML = `
      <div class="toolbar">
        <span style="font-size:13px;font-weight:700;">筛选实验组：</span>
        ${["ALL", "A", "B", "C", "D", "E"].map((e) => `<button class="btn ${state.perfFilterExp === e ? "btn-primary" : ""}" data-fexp="${e}">${e}</button>`).join("")}
        <span style="font-size:12px;color:var(--muted);margin-left:auto;">共 ${flatRows.length} 条实时 GPU 遥测（点击表头排序 · 预算红线 Uncapped p95 ≤ 16.7ms / GPU p95 ≤ 12.0ms）</span>
      </div>
      <table>
        <thead>
          <tr>
            ${th("id", "方案")}
            <th>AD 结论</th>
            ${th("view", "视角 / 条件")}
            ${th("fps", "FPS", true)}
            ${th("p50", "Uncapped p50", true)}
            ${th("p95", "Uncapped p95", true)}
            ${th("gp50", "GPU p50", true)}
            ${th("gp95", "GPU p95", true)}
            ${th("calls", "Calls", true)}
            ${th("tris", "Tris", true)}
            ${th("tex", "Tex", true)}
          </tr>
        </thead>
        <tbody>
          ${flatRows
            .map(
              (r) => `
            <tr>
              <td><strong>${esc(r.id)}</strong></td>
              <td><span class="${pillClass(r.verdict)}">${esc(r.verdict)}</span></td>
              <td>${esc(r.view)}</td>
              <td class="num">${r.fps.toFixed(1)}</td>
              <td class="num">${r.p50.toFixed(1)} ms</td>
              <td class="num ${r.p95 > 16.7 ? "warn" : "ok"}">${r.p95.toFixed(1)} ms</td>
              <td class="num">${r.gp50.toFixed(2)} ms</td>
              <td class="num ${r.gp95 > 12.0 ? "warn" : "ok"}">${r.gp95.toFixed(2)} ms</td>
              <td class="num ${r.calls > 300 ? "warn" : ""}">${r.calls}</td>
              <td class="num">${r.tris.toLocaleString()}</td>
              <td class="num">${r.tex}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    `;

    mainEl.querySelectorAll<HTMLButtonElement>("[data-fexp]").forEach((b) => {
      b.onclick = () => { state.perfFilterExp = b.dataset.fexp!; renderBody(); };
    });
    mainEl.querySelectorAll<HTMLElement>("[data-sort]").forEach((el) => {
      el.onclick = () => {
        const k = el.dataset.sort!;
        if (state.perfSortKey === k) state.perfSortAsc = !state.perfSortAsc;
        else { state.perfSortKey = k; state.perfSortAsc = k === "id" || k === "view"; }
        renderBody();
      };
    });
  }

  function renderLive() {
    const btns = manifest.variants
      .map((v) => `<button class="btn ${state.liveUrl === v.liveUrl ? "btn-primary" : ""}" data-live="${esc(v.liveUrl)}">${esc(v.id)} · ${esc(v.name)}</button>`)
      .join("");
    mainEl.innerHTML = `
      <div class="toolbar">
        <span style="font-size:13px;font-weight:700;">快速切换实时实验：</span>
        ${btns}
        <a class="btn btn-primary" style="margin-left:auto;" href="${esc(state.liveUrl)}" target="_blank">在新标签页全屏打开 ↗</a>
      </div>
      <iframe class="live-frame" src="${esc(state.liveUrl)}"></iframe>
    `;
    mainEl.querySelectorAll<HTMLButtonElement>("[data-live]").forEach((b) => {
      b.onclick = () => { state.liveUrl = b.dataset.live!; renderBody(); };
    });
  }

  function renderRound2() {
    const r2Boards = [
      {
        title: "Round 2 · 四大核心实景视点总览 (Hero Views)",
        desc: "光明街骑楼商业步行 · 三亚湾滨海木栈道望凤凰岛黄昏 · 三亚湾路雨后水洼驾驶 · 400m×300m 完整切片航拍。",
        url: "/art-lab/review/round2/board_r2_hero_views.png",
      },
      {
        title: "Round 2 · 20 视图全天候矩阵 (4 机位 × 5 天气)",
        desc: "正午晴 / 阴天 / 黄昏 / 雨后 / 夜景 × 步行街景 / 海岸步道 / 滨海驾驶 / 城市航拍 完整 20 组实时渲染对照与遥测。",
        url: "/art-lab/review/round2/board_r2_all_weather_matrix.png",
      },
      {
        title: "Round 2 · 美术迭代前后对照 (Iter 1 vs Iter 2)",
        desc: "逐项整改实证：补全首层中文商铺与灯箱遮阳棚、修复外围 668 栋 LOD1 屋顶与海岸远景地平线、消除木栈道栏杆与长椅穿模。",
        url: "/art-lab/review/round2/board_r2_before_after.png",
      },
      {
        title: "Round 2 · 雨后物理反射与夜景媒体立面",
        desc: "E1 RainShelter 骑楼干湿边界 + 平面水洼反射 + 中文商业灯箱自发光 + 凤凰岛 D3 昼夜隔离 LED 波浪。",
        url: "/art-lab/review/round2/board_r2_night_and_rain.png",
      },
    ];

    const r2Videos = [
      { title: "连续步行：光明街骑楼 → 滨海大道 → 三亚湾沙滩", url: "/art-lab/out/round2/videos/walk_street_to_beach.mp4" },
      { title: "连续驾驶：市区街道 → 三亚湾路雨后滨海大道", url: "/art-lab/out/round2/videos/drive_boulevard.mp4" },
      { title: "连续航拍：400m×300m 城市切片日落至入夜全天候环绕", url: "/art-lab/out/round2/videos/aerial_sunset.mp4" },
    ];

    mainEl.innerHTML = `
      <div class="toolbar" style="justify-content:space-between;">
        <div>
          <div style="font-size:15px;font-weight:700;">HAINAN ONLINE · Round 2 三亚湾统一实时城市切片 (400m × 300m)</div>
          <div style="font-size:12px;color:var(--muted);margin-top:2px;">47 栋 LOD0 核心建筑 + 668 栋 LOD1 外围城市 + 436 株真三维热带植被 + 281 件街道设施 + 凤凰岛 D1/D3 + E1/E3 全天候光照</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <a class="btn btn-primary" href="/city.html?cam=walk_street&weather=noon" target="_blank">进入实时城市漫游 (city.html) ↗</a>
          <a class="btn" href="/city.html?cam=walk_coast&weather=dusk" target="_blank">黄昏海滨望凤凰岛 ↗</a>
          <a class="btn" href="/city.html?cam=drive_boulevard&weather=post_rain" target="_blank">雨后滨海大道驾驶 ↗</a>
          <a class="btn" href="/city.html?cam=aerial_slice&weather=noon" target="_blank">城市切片航拍 ↗</a>
        </div>
      </div>

      <div class="section-head">
        <div class="section-title">Round 2 高清评审板（点击放大审查）</div>
        <div class="section-sub">云端 WebGL2 功能/视觉/稳定性验收通过 · 本地 Apple M5 实机签字脚本：<code>node art-lab/tools/verify_r2_local_m5.mjs</code></div>
      </div>
      <div class="grid-2">
        ${r2Boards
          .map(
            (b) => `
          <div class="card">
            <div class="card-thumb" data-lb-url="${esc(b.url)}" data-lb-title="${esc(b.title)}">
              <img src="${esc(b.url)}" loading="lazy" />
              <div class="overlay-tl">ROUND 2 HD BOARD · CLICK TO ZOOM</div>
            </div>
            <div class="card-body">
              <div class="card-title">${esc(b.title)}</div>
              <div class="card-desc">${esc(b.desc)}</div>
            </div>
          </div>`
          )
          .join("")}
      </div>

      <div class="section-head" style="margin-top:24px;">
        <div class="section-title">连续路线实机录像（无场景切换）</div>
        <div class="section-sub">检验从街道商业、滨海大道、木栈道到海滩远眺凤凰岛及日落入夜的连续空间体验</div>
      </div>
      <div class="grid-3">
        ${r2Videos
          .map(
            (v) => `
          <div class="card">
            <div class="card-body">
              <div class="card-title">${esc(v.title)}</div>
              <video controls preload="metadata" src="${esc(v.url)}"></video>
            </div>
          </div>`
          )
          .join("")}
      </div>

      <div class="section-head" style="margin-top:24px;">
        <div class="section-title">Round 2 权威交付文档</div>
        <div class="section-sub">点击在「AD 评审报告」页签中阅读完整 Markdown 报告</div>
      </div>
      <div class="toolbar">
        <button class="btn btn-primary" data-open-doc="/art-lab/review/round2/R2_AD_REVIEW_REPORT.md">独立 AD (H2) 审片报告</button>
        <button class="btn" data-open-doc="/art-lab/review/round2/R2_PERF_REPORT.md">性能与功能压测报告</button>
        <button class="btn" data-open-doc="/art-lab/review/round2/EXPANSION_PLAN_SANYA.md">三亚全域扩张规划 (含 Slice 02 泛化验证)</button>
        <button class="btn" data-open-doc="/art-lab/HANDOVER.md">持久化工程交接文档 (HANDOVER)</button>
      </div>
    `;

    bindLightboxTriggers();
    mainEl.querySelectorAll<HTMLButtonElement>("[data-open-doc]").forEach((btn) => {
      btn.onclick = () => {
        state.reportUrl = btn.dataset.openDoc!;
        state.tab = "reports";
        renderNav();
        renderBody();
      };
    });
  }

  async function renderReports() {
    const r2Docs = [
      { id: "r2_ad", title: "R2 · 独立 AD (H2) 审片报告", url: "/art-lab/review/round2/R2_AD_REVIEW_REPORT.md" },
      { id: "r2_perf", title: "R2 · 性能与功能压测报告", url: "/art-lab/review/round2/R2_PERF_REPORT.md" },
      { id: "r2_exp", title: "R2 · 三亚全域扩张规划", url: "/art-lab/review/round2/EXPANSION_PLAN_SANYA.md" },
      { id: "handover", title: "工程交接文档 (HANDOVER)", url: "/art-lab/HANDOVER.md" },
    ];
    const docButtons = [
      ...r2Docs,
      ...manifest.reports,
      ...manifest.variants.map((v) => ({ id: v.id, title: `${v.id} README`, url: v.readmeUrl })),
    ];
    const barHtml = docButtons
      .map((d) => `<button class="btn ${state.reportUrl === d.url ? "btn-primary" : ""}" data-doc="${esc(d.url)}">${esc(d.title)}</button>`)
      .join("");
    mainEl.innerHTML = `
      <div class="toolbar">${barHtml}</div>
      <div class="md-doc" id="md-doc">Loading markdown...</div>
    `;
    mainEl.querySelectorAll<HTMLButtonElement>("[data-doc]").forEach((b) => {
      b.onclick = () => { state.reportUrl = b.dataset.doc!; renderBody(); };
    });
    const resp = await fetch(state.reportUrl);
    const txt = await resp.text();
    document.getElementById("md-doc")!.innerHTML = renderSimpleMarkdown(txt);
  }

  function renderBody() {
    if (state.tab === "round2") renderRound2();
    else if (state.tab === "overview") renderOverview();
    else if (state.tab === "compare") renderCompare();
    else if (state.tab === "variants") renderVariants();
    else if (state.tab === "perf") renderPerf();
    else if (state.tab === "live") renderLive();
    else if (state.tab === "reports") void renderReports();
  }

  renderNav();
  renderBody();
}

main().catch((err) => {
  document.getElementById("app-main")!.innerHTML = `<div class="card" style="padding:20px;color:#ff7b72;">ERROR: ${esc(err.message)}</div>`;
});
