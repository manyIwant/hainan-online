/**
 * HAINAN ONLINE · CITY FORGE V3 — MODEL INSPECTOR
 *
 * Industrial-grade 3D Asset Verification Room directly loading REAL project GLB assets
 * from /world/cities/sanya/registry/asset_registry.json (Meshopt-decoded, Three.js WebGL2).
 *
 * Capabilities:
 * - Category filtering + live search across ALL V3 & V2 assets
 * - Orbit / Pan / Zoom + Front / Side / Back / Top / Eye (1.7m) / Perspective camera presets
 * - 5 Inspection Shading Modes: PBR Textured, Pure White Clay, Wireframe, World Normals, UV Checker
 * - LOD0 / LOD1 / LOD2 live switching + V3 vs V2 Baseline comparison toggle
 * - Bounding Box + real metric W x D x H dimensions + scale grid
 * - Live Vertex / Triangle / Sub-Mesh / Material / Texture / UV0 / Normals / File Size stats
 * - Collision Hull translucent wireframe overlay
 * - Real Reference Photo overlay (CC0 Wikimedia photos)
 * - Instant PNG screenshot export + automated window.__INSPECTOR__ API for QA verification
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

type ShadingMode = "pbr" | "clay" | "wireframe" | "normals" | "uv";
type LodLevel = "lod0" | "lod1" | "lod2";
type VersionMode = "v3" | "v2";

interface RegistryAsset {
  id: string;
  name: string;
  category: string;
  group?: string;
  version?: string;
  source?: string;
  license?: string;
  blend?: string;
  glb_lod0: string;
  glb_lod1?: string;
  glb_lod2?: string;
  glb_col?: string;
  glb_v2_baseline?: string;
  ref_photo?: string;
  ref_caption?: string;
}

class ModelInspectorApp {
  private canvas: HTMLCanvasElement;
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private controls: OrbitControls;
  private loader: GLTFLoader;

  private gridHelper: THREE.GridHelper;
  private axesHelper: THREE.AxesHelper;
  private bboxHelper: THREE.Box3Helper | null = null;

  private modelRoot = new THREE.Group();
  private collisionRoot = new THREE.Group();
  private originalMats = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();

  private clayMat: THREE.MeshStandardMaterial;
  private wireMat: THREE.MeshBasicMaterial;
  private normalMat: THREE.MeshNormalMaterial;
  private uvMat: THREE.MeshStandardMaterial;
  private colMat: THREE.MeshBasicMaterial;

  private assets: RegistryAsset[] = [];
  private currentAsset: RegistryAsset | null = null;
  private currentMode: ShadingMode = "pbr";
  private currentLod: LodLevel = "lod0";
  private currentVer: VersionMode = "v3";
  private showBBox = true;
  private showGrid = true;
  private showCollision = false;
  private showRef = false;
  private activeCat = "All";
  private modelBounds = new THREE.Box3();
  private modelCenter = new THREE.Vector3();
  private modelRadius = 5;

  constructor() {
    this.canvas = document.getElementById("viewport") as HTMLCanvasElement;
    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      antialias: true,
      preserveDrawingBuffer: true, // Enables crisp instant PNG screenshot export!
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x161b22);

    this.camera = new THREE.PerspectiveCamera(42, 1, 0.05, 4000);
    this.camera.position.set(14, 10, 14);

    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;

    // Neutral studio 3-point CAD lighting (clear shadow definition in both PBR and Pure Clay!)
    const hemi = new THREE.HemisphereLight(0xdbeafe, 0x334155, 1.15);
    this.scene.add(hemi);
    const key = new THREE.DirectionalLight(0xfff7ed, 2.2);
    key.position.set(28, 42, 24);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0x93c5fd, 0.9);
    rim.position.set(-24, 18, -28);
    this.scene.add(rim);

    // Metric scale floor grid + XYZ axes
    this.gridHelper = new THREE.GridHelper(60, 60, 0x38bdf8, 0x262f3d);
    this.scene.add(this.gridHelper);
    this.axesHelper = new THREE.AxesHelper(3);
    this.scene.add(this.axesHelper);

    this.scene.add(this.modelRoot);
    this.scene.add(this.collisionRoot);
    this.collisionRoot.visible = false;

    // Diagnostic Inspection Materials
    this.clayMat = new THREE.MeshStandardMaterial({
      color: 0xd8dce2,
      roughness: 0.85,
      metalness: 0.0,
    });
    this.wireMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      wireframe: true,
    });
    this.normalMat = new THREE.MeshNormalMaterial({ flatShading: false });
    this.uvMat = new THREE.MeshStandardMaterial({
      map: this.createUvCheckerTexture(),
      roughness: 0.7,
      metalness: 0.0,
    });
    this.colMat = new THREE.MeshBasicMaterial({
      color: 0xf59e0b,
      wireframe: true,
      transparent: true,
      opacity: 0.85,
      depthTest: false,
    });

    this.loader = new GLTFLoader();
    this.loader.setMeshoptDecoder(MeshoptDecoder);

    this.bindUI();
    this.resize();
    window.addEventListener("resize", () => this.resize());
    this.animate();
    this.exposeAutomationAPI();
    this.loadRegistry();
  }

  private createUvCheckerTexture(): THREE.CanvasTexture {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext("2d")!;
    const cells = 8;
    const step = 512 / cells;
    for (let y = 0; y < cells; y++) {
      for (let x = 0; x < cells; x++) {
        ctx.fillStyle = (x + y) % 2 === 0 ? "#e2e8f0" : "#1e293b";
        ctx.fillRect(x * step, y * step, step, step);
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 2;
        ctx.strokeRect(x * step + 1, y * step + 1, step - 2, step - 2);
        ctx.fillStyle = (x + y) % 2 === 0 ? "#0f172a" : "#38bdf8";
        ctx.font = "bold 18px monospace";
        ctx.fillText(`${String.fromCharCode(65 + x)}${y + 1}`, x * step + 10, y * step + 28);
      }
    }
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  private resize() {
    const wrap = this.canvas.parentElement!;
    const w = Math.max(1, wrap.clientWidth);
    const h = Math.max(1, wrap.clientHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private animate = () => {
    requestAnimationFrame(this.animate);
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  };

  private async loadRegistry() {
    const res = await fetch("/world/cities/sanya/registry/asset_registry.json?t=" + Date.now());
    const data = await res.json();
    const rawList: any[] = data.assets || data.entries || [];
    this.assets = rawList
      .filter((a) => a.glb_lod0 || a.glb)
      .map((a) => ({
        id: a.id,
        name: a.name || a.id,
        category: a.category || "Other",
        group: a.group || a.subtype || "",
        version: a.version || "V3",
        source: a.source || "CITY FORGE V3",
        license: a.license || "CC-BY / Self-Authored",
        blend: a.blend || a.source_blend || "—",
        glb_lod0: a.glb_lod0 || a.glb,
        glb_lod1: a.glb_lod1,
        glb_lod2: a.glb_lod2,
        glb_col: a.glb_col || a.collision_glb,
        glb_v2_baseline: a.glb_v2_baseline,
        ref_photo: a.ref_photo,
        ref_caption: a.ref_caption,
      }));

    this.renderCategoryTabs();
    this.renderAssetList();

    // Auto-select URL ?asset=<id> or default to Phoenix Island Tower 01 V3!
    const params = new URLSearchParams(window.location.search);
    const reqId = params.get("asset");
    const first =
      (reqId ? this.assets.find((a) => a.id === reqId) : null) ||
      this.assets.find((a) => a.id === "sanya_phoenix_tower_01_oceandream") ||
      this.assets[0];
    if (first) {
      await this.selectAsset(first.id);
    }
  }

  private renderCategoryTabs() {
    const cats = ["All", ...Array.from(new Set(this.assets.map((a) => a.category)))];
    const el = document.getElementById("cat-tabs")!;
    el.innerHTML = "";
    for (const c of cats) {
      const btn = document.createElement("button");
      btn.className = "cat-btn" + (c === this.activeCat ? " active" : "");
      const cnt = c === "All" ? this.assets.length : this.assets.filter((a) => a.category === c).length;
      btn.textContent = `${c} (${cnt})`;
      btn.onclick = () => {
        this.activeCat = c;
        this.renderCategoryTabs();
        this.renderAssetList();
      };
      el.appendChild(btn);
    }
  }

  private renderAssetList() {
    const q = (document.getElementById("search-input") as HTMLInputElement).value.trim().toLowerCase();
    const listEl = document.getElementById("asset-list")!;
    listEl.innerHTML = "";
    const filtered = this.assets.filter((a) => {
      if (this.activeCat !== "All" && a.category !== this.activeCat) return false;
      if (!q) return true;
      return (
        a.id.toLowerCase().includes(q) ||
        a.name.toLowerCase().includes(q) ||
        a.category.toLowerCase().includes(q) ||
        (a.group || "").toLowerCase().includes(q)
      );
    });
    for (const a of filtered) {
      const item = document.createElement("div");
      item.className = "asset-item" + (this.currentAsset?.id === a.id ? " selected" : "");
      item.innerHTML = `
        <div class="asset-title">
          <span>${a.name}</span>
          <span class="ver-badge ${a.version === "V3" ? "v3" : ""}">${a.version || "V3"}</span>
        </div>
        <div class="asset-sub">
          <span>${a.id}</span>
          <span>${a.group || a.category}</span>
        </div>`;
      item.onclick = () => this.selectAsset(a.id);
      listEl.appendChild(item);
    }
  }

  public async selectAsset(id: string) {
    const a = this.assets.find((x) => x.id === id);
    if (!a) return;
    this.currentAsset = a;
    this.currentLod = "lod0";
    this.currentVer = "v3";
    this.renderAssetList();
    this.updateLodAndVerButtons();
    this.updateRefOverlay();
    await this.loadCurrentModel();
  }

  private resolveCurrentGlbPath(): string {
    const a = this.currentAsset!;
    if (this.currentVer === "v2" && a.glb_v2_baseline) {
      return a.glb_v2_baseline;
    }
    if (this.currentLod === "lod1" && a.glb_lod1) return a.glb_lod1;
    if (this.currentLod === "lod2" && a.glb_lod2) return a.glb_lod2;
    return a.glb_lod0;
  }

  private async loadCurrentModel() {
    if (!this.currentAsset) return;
    const relPath = this.resolveCurrentGlbPath();
    const url = "/" + relPath.replace(/^\/+/, "");
    const loadingEl = document.getElementById("vp-loading")!;
    loadingEl.style.display = "flex";
    loadingEl.textContent = `Loading ${relPath}...`;

    // Clear previous meshes cleanly
    this.clearGroup(this.modelRoot);
    this.clearGroup(this.collisionRoot);
    this.originalMats.clear();
    if (this.bboxHelper) {
      this.scene.remove(this.bboxHelper);
      this.bboxHelper = null;
    }

    try {
      const headRes = await fetch(url, { method: "HEAD" });
      const fileBytes = Number(headRes.headers.get("content-length") || "0");

      const gltf = await this.loader.loadAsync(url);
      const root = gltf.scene;

      // Center XZ on origin and rest bottom on Y = 0 for clean CAD inspection!
      const rawBox = new THREE.Box3().setFromObject(root);
      const rawCenter = rawBox.getCenter(new THREE.Vector3());
      root.position.set(-rawCenter.x, -rawBox.min.y, -rawCenter.z);
      root.updateMatrixWorld(true);

      this.modelRoot.add(root);

      // Compute final centered bounds & collect geometry/material telemetry
      this.modelBounds = new THREE.Box3().setFromObject(this.modelRoot);
      const size = this.modelBounds.getSize(new THREE.Vector3());
      this.modelCenter = this.modelBounds.getCenter(new THREE.Vector3());
      this.modelRadius = Math.max(0.5, size.length() * 0.5);

      // Update adaptive floor grid size
      this.scene.remove(this.gridHelper);
      const gridSpan = Math.max(10, Math.ceil(Math.max(size.x, size.z) * 2.5 / 10) * 10);
      this.gridHelper = new THREE.GridHelper(gridSpan, Math.min(80, gridSpan), 0x38bdf8, 0x262f3d);
      this.gridHelper.visible = this.showGrid;
      this.scene.add(this.gridHelper);

      this.bboxHelper = new THREE.Box3Helper(this.modelBounds, 0x38bdf8);
      this.bboxHelper.visible = this.showBBox;
      this.scene.add(this.bboxHelper);

      // Gather stats & store original PBR materials
      let verts = 0, tris = 0, meshes = 0;
      let hasAllUv = true, hasAllNorm = true;
      const matSet = new Set<THREE.Material>();
      const texSet = new Set<THREE.Texture>();

      root.traverse((obj) => {
        if ((obj as THREE.Mesh).isMesh) {
          const mesh = obj as THREE.Mesh;
          meshes++;
          const g = mesh.geometry;
          const pos = g.attributes.position;
          if (pos) verts += pos.count;
          if (g.index) tris += g.index.count / 3;
          else if (pos) tris += pos.count / 3;
          if (!g.attributes.uv) hasAllUv = false;
          if (!g.attributes.normal) hasAllNorm = false;

          this.originalMats.set(mesh, mesh.material);
          const mArr = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
          for (const m of mArr) {
            if (!m) continue;
            matSet.add(m);
            const std = m as THREE.MeshStandardMaterial;
            if (std.map) texSet.add(std.map);
            if (std.normalMap) texSet.add(std.normalMap);
            if (std.roughnessMap) texSet.add(std.roughnessMap);
          }
        }
      });

      this.applyShadingMode(this.currentMode);
      this.setCameraPreset("persp");

      // Load Collision Hull if available
      if (this.currentAsset.glb_col) {
        try {
          const colGltf = await this.loader.loadAsync("/" + this.currentAsset.glb_col.replace(/^\/+/, ""));
          const colScene = colGltf.scene;
          colScene.position.set(-rawCenter.x, -rawBox.min.y, -rawCenter.z);
          colScene.traverse((o) => {
            if ((o as THREE.Mesh).isMesh) {
              (o as THREE.Mesh).material = this.colMat;
            }
          });
          this.collisionRoot.add(colScene);
        } catch {
          // optional collision missing
        }
      }
      this.collisionRoot.visible = this.showCollision;

      // Update Right Telemetry Panel & Top HUD Pills
      const a = this.currentAsset;
      const dimsStr = `${size.x.toFixed(2)}m × ${size.z.toFixed(2)}m × ${size.y.toFixed(2)}m`;
      document.getElementById("vp-asset-pill")!.textContent = `${a.name} (${a.id})`;
      document.getElementById("vp-dims-pill")!.textContent = dimsStr;
      document.getElementById("vp-mode-pill")!.textContent = `${this.currentMode.toUpperCase()} · ${this.currentVer.toUpperCase()} · ${this.currentLod.toUpperCase()}`;

      document.getElementById("st-id")!.textContent = a.id;
      document.getElementById("st-dims")!.textContent = dimsStr;
      document.getElementById("st-verts")!.textContent = verts.toLocaleString();
      document.getElementById("st-tris")!.textContent = Math.round(tris).toLocaleString();
      document.getElementById("st-meshes")!.textContent = String(meshes);
      document.getElementById("st-mats")!.textContent = `${matSet.size} mats / ${texSet.size} maps`;
      const uvEl = document.getElementById("st-uv")!;
      uvEl.textContent = `${hasAllUv ? "UV0 OK" : "NO UV"} · ${hasAllNorm ? "NORM OK" : "NO NORM"}`;
      uvEl.className = "v " + (hasAllUv && hasAllNorm ? "ok" : "warn");
      document.getElementById("st-size")!.textContent = fileBytes > 0 ? `${(fileBytes / 1024).toFixed(1)} KB` : "—";

      document.getElementById("st-cat")!.textContent = `${a.category} / ${a.group || "—"}`;
      document.getElementById("st-lic")!.textContent = a.license || "CC-BY / Self-Authored";
      document.getElementById("st-blend")!.textContent = (a.blend || "—").split("/").pop() || "—";
      document.getElementById("st-glb")!.textContent = relPath.split("/").pop() || relPath;

      // Render Materials list
      const matListEl = document.getElementById("mat-list")!;
      matListEl.innerHTML = "";
      for (const m of matSet) {
        const std = m as THREE.MeshStandardMaterial;
        const hex = std.color ? "#" + std.color.getHexString() : "#888888";
        const row = document.createElement("div");
        row.className = "mat-row";
        row.innerHTML = `<span class="mat-swatch" style="background:${hex}"></span><span>${m.name || "Unnamed"}</span>`;
        matListEl.appendChild(row);
      }
    } catch (err) {
      console.error("[Inspector] Failed to load GLB:", url, err);
      document.getElementById("vp-asset-pill")!.textContent = `ERROR loading ${relPath}`;
    } finally {
      loadingEl.style.display = "none";
    }
  }

  public applyShadingMode(mode: ShadingMode) {
    this.currentMode = mode;
    this.modelRoot.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        if (mode === "pbr") {
          const orig = this.originalMats.get(mesh);
          if (orig) mesh.material = orig;
        } else if (mode === "clay") {
          mesh.material = this.clayMat;
        } else if (mode === "wireframe") {
          mesh.material = this.wireMat;
        } else if (mode === "normals") {
          mesh.material = this.normalMat;
        } else if (mode === "uv") {
          mesh.material = this.uvMat;
        }
      }
    });
    document.querySelectorAll("#shading-bar button").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-mode") === mode);
    });
    document.getElementById("vp-mode-pill")!.textContent = `${mode.toUpperCase()} · ${this.currentVer.toUpperCase()} · ${this.currentLod.toUpperCase()}`;
  }

  public setCameraPreset(preset: string) {
    const c = this.modelCenter.clone();
    const r = this.modelRadius;
    const dist = r * 2.55;
    if (preset === "front") {
      this.camera.position.set(c.x, c.y, c.z + dist);
    } else if (preset === "back") {
      this.camera.position.set(c.x, c.y, c.z - dist);
    } else if (preset === "side") {
      this.camera.position.set(c.x + dist, c.y, c.z);
    } else if (preset === "top") {
      this.camera.position.set(c.x, c.y + dist * 1.15, c.z + 0.01);
    } else if (preset === "eye") {
      this.camera.position.set(c.x - dist * 0.4, 1.7, c.z + dist * 0.85);
      c.y = Math.min(c.y, Math.max(1.7, this.modelBounds.max.y * 0.38));
    } else {
      // Three-quarter architectural perspective
      this.camera.position.set(c.x - dist * 0.58, c.y + dist * 0.42, c.z + dist * 0.82);
    }
    this.controls.target.copy(c);
    this.controls.update();
    document.querySelectorAll("#camera-bar button[data-cam]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-cam") === preset);
    });
  }

  private updateLodAndVerButtons() {
    const a = this.currentAsset;
    document.querySelectorAll("#lod-bar button").forEach((b) => {
      const lod = b.getAttribute("data-lod") as LodLevel;
      const avail = lod === "lod0" || (lod === "lod1" && !!a?.glb_lod1) || (lod === "lod2" && !!a?.glb_lod2);
      (b as HTMLButtonElement).disabled = !avail;
      (b as HTMLButtonElement).style.opacity = avail ? "1" : "0.35";
      b.classList.toggle("active", lod === this.currentLod);
    });
    document.querySelectorAll("#ver-bar button").forEach((b) => {
      const ver = b.getAttribute("data-ver") as VersionMode;
      const avail = ver === "v3" || !!a?.glb_v2_baseline;
      (b as HTMLButtonElement).disabled = !avail;
      (b as HTMLButtonElement).style.opacity = avail ? "1" : "0.35";
      b.classList.toggle("active", ver === this.currentVer);
    });
    const colBtn = document.getElementById("btn-col") as HTMLButtonElement;
    colBtn.disabled = !a?.glb_col;
    colBtn.style.opacity = a?.glb_col ? "1" : "0.35";
  }

  private updateRefOverlay() {
    const wrap = document.getElementById("ref-overlay")!;
    const img = document.getElementById("ref-img") as HTMLImageElement;
    const cap = document.getElementById("ref-caption")!;
    const btn = document.getElementById("btn-ref") as HTMLButtonElement;
    const hasRef = !!this.currentAsset?.ref_photo;
    btn.disabled = !hasRef;
    btn.style.opacity = hasRef ? "1" : "0.35";
    if (hasRef && this.showRef) {
      img.src = "/" + this.currentAsset!.ref_photo!.replace(/^\/+/, "");
      cap.textContent = this.currentAsset!.ref_caption || "Real Sanya Reference";
      wrap.style.display = "flex";
    } else {
      wrap.style.display = "none";
    }
  }

  private clearGroup(g: THREE.Group) {
    while (g.children.length > 0) {
      const ch = g.children[0];
      g.remove(ch);
    }
  }

  private bindUI() {
    document.getElementById("search-input")!.addEventListener("input", () => this.renderAssetList());

    document.querySelectorAll("#shading-bar button").forEach((b) => {
      b.addEventListener("click", () => this.applyShadingMode(b.getAttribute("data-mode") as ShadingMode));
    });

    document.querySelectorAll("#camera-bar button[data-cam]").forEach((b) => {
      b.addEventListener("click", () => this.setCameraPreset(b.getAttribute("data-cam")!));
    });

    document.querySelectorAll("#lod-bar button").forEach((b) => {
      b.addEventListener("click", async () => {
        this.currentLod = b.getAttribute("data-lod") as LodLevel;
        this.updateLodAndVerButtons();
        await this.loadCurrentModel();
      });
    });

    document.querySelectorAll("#ver-bar button").forEach((b) => {
      b.addEventListener("click", async () => {
        this.currentVer = b.getAttribute("data-ver") as VersionMode;
        this.updateLodAndVerButtons();
        await this.loadCurrentModel();
      });
    });

    document.getElementById("btn-bbox")!.addEventListener("click", (e) => {
      this.showBBox = !this.showBBox;
      if (this.bboxHelper) this.bboxHelper.visible = this.showBBox;
      (e.target as HTMLElement).classList.toggle("active", this.showBBox);
    });

    document.getElementById("btn-grid")!.addEventListener("click", (e) => {
      this.showGrid = !this.showGrid;
      this.gridHelper.visible = this.showGrid;
      (e.target as HTMLElement).classList.toggle("active", this.showGrid);
    });

    document.getElementById("btn-col")!.addEventListener("click", (e) => {
      this.showCollision = !this.showCollision;
      this.collisionRoot.visible = this.showCollision;
      (e.target as HTMLElement).classList.toggle("active", this.showCollision);
    });

    document.getElementById("btn-ref")!.addEventListener("click", (e) => {
      this.showRef = !this.showRef;
      (e.target as HTMLElement).classList.toggle("active", this.showRef);
      this.updateRefOverlay();
    });

    document.getElementById("btn-shot")!.addEventListener("click", () => {
      this.renderer.render(this.scene, this.camera);
      const a = document.createElement("a");
      a.download = `${this.currentAsset?.id || "asset"}_${this.currentMode}_${this.currentLod}.png`;
      a.href = this.canvas.toDataURL("image/png");
      a.click();
    });

    window.addEventListener("keydown", (e) => {
      if ((e.target as HTMLElement).tagName === "INPUT") return;
      if (e.key === "1") this.applyShadingMode("pbr");
      else if (e.key === "2") this.applyShadingMode("clay");
      else if (e.key === "3") this.applyShadingMode("wireframe");
      else if (e.key === "4") this.applyShadingMode("normals");
      else if (e.key === "5") this.applyShadingMode("uv");
    });
  }

  private exposeAutomationAPI() {
    (window as any).__INSPECTOR__ = {
      selectAsset: (id: string) => this.selectAsset(id),
      setMode: (m: ShadingMode) => this.applyShadingMode(m),
      setCamera: (p: string) => this.setCameraPreset(p),
      setLod: async (l: LodLevel) => {
        this.currentLod = l;
        this.updateLodAndVerButtons();
        await this.loadCurrentModel();
      },
      setVersion: async (v: VersionMode) => {
        this.currentVer = v;
        this.updateLodAndVerButtons();
        await this.loadCurrentModel();
      },
      getStats: () => ({
        assetCount: this.assets.length,
        currentId: this.currentAsset?.id,
        mode: this.currentMode,
        lod: this.currentLod,
        version: this.currentVer,
        dims: document.getElementById("st-dims")?.textContent,
        tris: document.getElementById("st-tris")?.textContent,
        uv: document.getElementById("st-uv")?.textContent,
      }),
    };
  }
}

new ModelInspectorApp();
