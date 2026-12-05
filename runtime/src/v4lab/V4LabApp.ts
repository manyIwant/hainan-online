/**
 * HAINAN ONLINE · CITY FORGE V4 — RECONSTRUCTION LAB (Synchronized Dual-Viewport 3D WebGL2 Lab).
 *
 * Lets artists & engineers directly compare ANY two real project GLB models side-by-side
 * with locked 1:1 synchronized OrbitControls, 5 diagnostic shading modes, LOD0/1/2 switching,
 * 1.7m First-Person Street Eye-Level inspection, Wikimedia Reference Photo overlay,
 * live GPU/DrawCall/VRAM telemetry, and fixed-camera composite PNG export!
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

type ShadeMode = "pbr" | "clay" | "wireframe" | "normals" | "uv";
type LodLevel = "lod0" | "lod1" | "lod2";

interface LabAsset {
  id: string;
  label: string;
  version: string;
  source: string;
  lod0: string;
  lod1?: string;
  lod2?: string;
  kind: "building" | "flora";
}

const LAB_CATALOG: LabAsset[] = [
  {
    id: "v4_exp_d",
    label: "V4 · Exp D — AAA Hybrid (Trim + 16-Room Atlas + Decals)",
    version: "V4-D",
    source: "sanya_v4_4experiments.blend · osm_w548104592",
    lod0: "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod0.glb",
    lod1: "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod1.glb",
    lod2: "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod2.glb",
    kind: "building",
  },
  {
    id: "v4_exp_a",
    label: "V4 · Exp A — Precision Geometry + Clean PBR",
    version: "V4-A",
    source: "sanya_v4_4experiments.blend · osm_w548104592",
    lod0: "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod0.glb",
    lod1: "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod1.glb",
    lod2: "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod2.glb",
    kind: "building",
  },
  {
    id: "v4_exp_b",
    label: "V4 · Exp B — Image-Driven Photo Relief Recon",
    version: "V4-B",
    source: "COLMAP 3.9.1 + OpenCV Homography (ref_01)",
    lod0: "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod0.glb",
    lod1: "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod1.glb",
    lod2: "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod2.glb",
    kind: "building",
  },
  {
    id: "v4_exp_c",
    label: "V4 · Exp C — Reference Split-Grammar Procedural",
    version: "V4-C",
    source: "facade_grammar_spec.json · SplitZ/SplitX",
    lod0: "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod0.glb",
    lod1: "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod1.glb",
    lod2: "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod2.glb",
    kind: "building",
  },
  {
    id: "v3_baseline",
    label: "V3 Baseline — Old Town Shop (arch_04_oldtown_shop)",
    version: "V3",
    source: "sanya_archetypes_v3.blend (Pre-V4 Baseline)",
    lod0: "assets/glb/archetypes/arch_04_oldtown_shop_lod0.glb",
    lod1: "assets/glb/archetypes/arch_04_oldtown_shop_lod1.glb",
    lod2: "assets/glb/archetypes/arch_04_oldtown_shop_lod2.glb",
    kind: "building",
  },
  {
    id: "v4_flora_terminalia",
    label: "V4 Flora — 小叶榄仁 (Branch + Rosette Cards)",
    version: "V4-Flora",
    source: "sanya_flora_v4_hero.blend (Alpha-Cutout Cards)",
    lod0: "assets/glb/v4_flora/v4_terminalia_mantaly_lod0.glb",
    lod1: "assets/glb/v4_flora/v4_terminalia_mantaly_lod1.glb",
    lod2: "assets/glb/v4_flora/v4_terminalia_mantaly_lod2.glb",
    kind: "flora",
  },
  {
    id: "v3_flora_terminalia",
    label: "V3 Flora — 小叶榄仁 (Old Blocky Icospheres)",
    version: "V3-Flora",
    source: "sanya_flora_v3.blend (Baseline)",
    lod0: "assets/glb/flora_v3/flora_terminalia_mantaly_lod0.glb",
    lod1: "assets/glb/flora_v3/flora_terminalia_mantaly_lod1.glb",
    lod2: "assets/glb/flora_v3/flora_terminalia_mantaly_lod2.glb",
    kind: "flora",
  },
  {
    id: "v4_flora_coconut",
    label: "V4 Flora — 海岸椰子树 (3D V-Fold Alpha Fronds)",
    version: "V4-Flora",
    source: "sanya_flora_v4_hero.blend",
    lod0: "assets/glb/v4_flora/v4_coconut_palm_lod0.glb",
    lod1: "assets/glb/v4_flora/v4_coconut_palm_lod1.glb",
    lod2: "assets/glb/v4_flora/v4_coconut_palm_lod2.glb",
    kind: "flora",
  },
  {
    id: "v3_flora_coconut",
    label: "V3 Flora — 海岸椰子树 (V3 Baseline)",
    version: "V3-Flora",
    source: "sanya_flora_v3.blend (Baseline)",
    lod0: "assets/glb/flora_v3/flora_coconut_tall_lod0.glb",
    lod1: "assets/glb/flora_v3/flora_coconut_tall_lod1.glb",
    lod2: "assets/glb/flora_v3/flora_coconut_tall_lod2.glb",
    kind: "flora",
  },
  {
    id: "v4_flora_royal",
    label: "V4 Flora — 大王椰子 (Bottle Trunk + Plumose)",
    version: "V4-Flora",
    source: "sanya_flora_v4_hero.blend",
    lod0: "assets/glb/v4_flora/v4_royal_palm_lod0.glb",
    lod1: "assets/glb/v4_flora/v4_royal_palm_lod1.glb",
    lod2: "assets/glb/v4_flora/v4_royal_palm_lod2.glb",
    kind: "flora",
  },
  {
    id: "v3_flora_royal",
    label: "V3 Flora — 大王椰子 (V3 Baseline)",
    version: "V3-Flora",
    source: "sanya_flora_v3.blend (Baseline)",
    lod0: "assets/glb/flora_v3/flora_royal_palm_lod0.glb",
    lod1: "assets/glb/flora_v3/flora_royal_palm_lod1.glb",
    lod2: "assets/glb/flora_v3/flora_royal_palm_lod2.glb",
    kind: "flora",
  },
];

interface ViewportUnit {
  side: "left" | "right";
  canvas: HTMLCanvasElement;
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  controls: OrbitControls;
  modelRoot: THREE.Group;
  origMats: Map<THREE.Mesh, THREE.Material | THREE.Material[]>;
  asset: LabAsset;
  bounds: THREE.Box3;
  stats: Record<string, any>;
}

class V4ReconstructionLab {
  private loader: GLTFLoader;
  private left!: ViewportUnit;
  private right!: ViewportUnit;
  private syncEnabled = true;
  private syncing = false;
  private currentMode: ShadeMode = "pbr";
  private currentLod: LodLevel = "lod0";
  private showRef = false;

  private clayMat: THREE.MeshStandardMaterial;
  private wireMat: THREE.MeshBasicMaterial;
  private normMat: THREE.MeshNormalMaterial;
  private uvMat: THREE.MeshStandardMaterial;

  constructor() {
    this.loader = new GLTFLoader();
    this.loader.setMeshoptDecoder(MeshoptDecoder);

    this.clayMat = new THREE.MeshStandardMaterial({ color: 0xd4d8de, roughness: 0.85, metalness: 0.0 });
    this.wireMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true });
    this.normMat = new THREE.MeshNormalMaterial();
    this.uvMat = new THREE.MeshStandardMaterial({ map: this.makeUvTex(), roughness: 0.7 });

    this.left = this.createViewport("left", "canvas-left", LAB_CATALOG[4]);  // V3 Baseline
    this.right = this.createViewport("right", "canvas-right", LAB_CATALOG[0]); // V4 Exp D AAA Hybrid

    this.bindSync(this.left, this.right);
    this.bindSync(this.right, this.left);
    this.populateSelectors();
    this.bindUI();
    this.resizeAll();
    window.addEventListener("resize", () => this.resizeAll());

    this.animate();
    this.exposeAPI();
    this.bootLoad();
  }

  private makeUvTex(): THREE.CanvasTexture {
    const c = document.createElement("canvas");
    c.width = 512; c.height = 512;
    const ctx = c.getContext("2d")!;
    const step = 64;
    for (let y = 0; y < 8; y++) {
      for (let x = 0; x < 8; x++) {
        ctx.fillStyle = (x + y) % 2 === 0 ? "#e2e8f0" : "#1e293b";
        ctx.fillRect(x * step, y * step, step, step);
        ctx.strokeStyle = "#38bdf8";
        ctx.strokeRect(x * step + 1, y * step + 1, step - 2, step - 2);
      }
    }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }

  private createViewport(side: "left" | "right", canvasId: string, initial: LabAsset): ViewportUnit {
    const canvas = document.getElementById(canvasId) as HTMLCanvasElement;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.02;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x9ec6e4); // Natural Sanya coastal daylight sky (not dark studio!)

    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 2000);
    camera.position.set(-22, 10, 30);

    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    // Calibrated Sanya Tropical Daylight Lighting (identical across both viewports!)
    const hemi = new THREE.HemisphereLight(0xcbe8ff, 0x7c7264, 0.95);
    scene.add(hemi);
    const sun = new THREE.DirectionalLight(0xfff5e4, 2.35);
    sun.position.set(-26, 38, 28);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -28;
    sun.shadow.camera.right = 28;
    sun.shadow.camera.top = 34;
    sun.shadow.camera.bottom = -20;
    sun.shadow.bias = -0.0004;
    scene.add(sun);
    const fill = new THREE.DirectionalLight(0x8ec5f0, 0.55);
    fill.position.set(26, 16, -24);
    scene.add(fill);

    // Subtle Sanya granite pedestrian street ground plane + metric grid
    const gnd = new THREE.Mesh(
      new THREE.PlaneGeometry(160, 160),
      new THREE.MeshStandardMaterial({ color: 0x7e7a72, roughness: 0.88 })
    );
    gnd.rotation.x = -Math.PI / 2;
    gnd.position.y = -0.01;
    gnd.receiveShadow = true;
    scene.add(gnd);
    const grid = new THREE.GridHelper(60, 60, 0x4b5563, 0x5c6470);
    (grid.material as THREE.Material).transparent = true;
    (grid.material as THREE.Material).opacity = 0.25;
    scene.add(grid);

    const modelRoot = new THREE.Group();
    scene.add(modelRoot);

    return {
      side, canvas, renderer, scene, camera, controls, modelRoot,
      origMats: new Map(), asset: initial, bounds: new THREE.Box3(), stats: {},
    };
  }

  private bindSync(src: ViewportUnit, dst: ViewportUnit) {
    src.controls.addEventListener("change", () => {
      if (!this.syncEnabled || this.syncing) return;
      this.syncing = true;
      dst.camera.position.copy(src.camera.position);
      dst.camera.quaternion.copy(src.camera.quaternion);
      dst.controls.target.copy(src.controls.target);
      dst.controls.update();
      this.syncing = false;
    });
  }

  private resizeAll() {
    for (const vp of [this.left, this.right]) {
      const p = vp.canvas.parentElement!;
      const w = Math.max(1, p.clientWidth);
      const h = Math.max(1, p.clientHeight);
      vp.renderer.setSize(w, h, false);
      vp.camera.aspect = w / h;
      vp.camera.updateProjectionMatrix();
    }
  }

  private animate = () => {
    requestAnimationFrame(this.animate);
    for (const vp of [this.left, this.right]) {
      vp.controls.update();
      vp.renderer.render(vp.scene, vp.camera);
    }
  };

  private async bootLoad() {
    await Promise.all([this.loadViewport(this.left), this.loadViewport(this.right)]);
    this.setCameraPreset("oblique");
  }

  public async loadViewport(vp: ViewportUnit) {
    const loadEl = document.getElementById(`load-${vp.side}`)!;
    loadEl.style.display = "flex";
    const rel = (this.currentLod === "lod1" && vp.asset.lod1)
      ? vp.asset.lod1
      : (this.currentLod === "lod2" && vp.asset.lod2)
      ? vp.asset.lod2
      : vp.asset.lod0;
    const url = "/" + rel.replace(/^\/+/, "");

    while (vp.modelRoot.children.length > 0) vp.modelRoot.remove(vp.modelRoot.children[0]);
    vp.origMats.clear();

    try {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status} loading ${url}`);
      const buf = await resp.arrayBuffer();
      const fileBytes = buf.byteLength;
      const gltf = await this.loader.parseAsync(buf, "/");
      const root = gltf.scene;

      // Center XZ and ground bottom on Y = 0
      const box = new THREE.Box3().setFromObject(root);
      const ctr = box.getCenter(new THREE.Vector3());
      root.position.set(-ctr.x, -box.min.y, -ctr.z);
      root.updateMatrixWorld(true);
      vp.modelRoot.add(root);
      vp.bounds = new THREE.Box3().setFromObject(vp.modelRoot);

      let tris = 0, verts = 0, meshes = 0;
      const matSet = new Set<THREE.Material>();
      const texSet = new Set<THREE.Texture>();
      root.traverse((o) => {
        if ((o as THREE.Mesh).isMesh) {
          const m = o as THREE.Mesh;
          meshes++;
          m.castShadow = true;
          m.receiveShadow = true;
          const g = m.geometry;
          const pos = g.attributes.position;
          if (pos) verts += pos.count;
          if (g.index) tris += g.index.count / 3;
          else if (pos) tris += pos.count / 3;
          vp.origMats.set(m, m.material);
          const arr = Array.isArray(m.material) ? m.material : [m.material];
          for (const mt of arr) {
            if (!mt) continue;
            matSet.add(mt);
            const std = mt as THREE.MeshStandardMaterial;
            for (const tx of [std.map, std.normalMap, std.roughnessMap, std.emissiveMap]) {
              if (tx) texSet.add(tx);
            }
          }
        }
      });

      this.applyShadeToViewport(vp, this.currentMode);
      vp.renderer.render(vp.scene, vp.camera);

      // Estimate GPU VRAM (geometry buffers + uncompressed RGBA8 mipmapped textures)
      let texBytes = 0;
      for (const tx of texSet) {
        const im = tx.image as any;
        const w = im?.width || 512, h = im?.height || 512;
        texBytes += w * h * 4 * 1.33;
      }
      const geomBytes = verts * 32 + tris * 12;
      const estVramMb = (texBytes + geomBytes) / (1024 * 1024);
      const sz = vp.bounds.getSize(new THREE.Vector3());

      vp.stats = {
        id: vp.asset.id,
        label: vp.asset.label,
        lod: this.currentLod,
        tris: Math.round(tris),
        verts,
        drawCalls: vp.renderer.info.render.calls,
        meshes,
        materials: matSet.size,
        textures: texSet.size,
        vramMb: Number(estVramMb.toFixed(2)),
        fileKb: Number((fileBytes / 1024).toFixed(1)),
        dims: `${sz.x.toFixed(1)}×${sz.z.toFixed(1)}×${sz.y.toFixed(1)}m`,
        path: rel,
      };
      this.updateTelemetryCard(vp);
    } catch (err) {
      console.error("[V4Lab] Error loading", url, err);
    } finally {
      loadEl.style.display = "none";
    }
  }

  private updateTelemetryCard(vp: ViewportUnit) {
    const p = vp.side === "left" ? "tl" : "tr";
    const s = vp.stats;
    document.getElementById(`${p}-name`)!.textContent = vp.asset.label;
    document.getElementById(`${p}-ver`)!.textContent = `${vp.asset.version} · ${this.currentLod.toUpperCase()}`;
    document.getElementById(`${p}-tris`)!.textContent = s.tris.toLocaleString();
    document.getElementById(`${p}-verts`)!.textContent = s.verts.toLocaleString();
    document.getElementById(`${p}-dc`)!.textContent = String(s.drawCalls);
    document.getElementById(`${p}-mats`)!.textContent = String(s.materials);
    document.getElementById(`${p}-tex`)!.textContent = String(s.textures);
    document.getElementById(`${p}-vram`)!.textContent = `${s.vramMb} MB`;
    document.getElementById(`${p}-kb`)!.textContent = `${s.fileKb} KB`;
    document.getElementById(`${p}-dims`)!.textContent = s.dims;
    document.getElementById(`${p}-path`)!.textContent = `${s.path}  |  ${vp.asset.source}`;
    document.getElementById(`badge-${vp.side}`)!.textContent = `${vp.side.toUpperCase()} · ${this.currentMode.toUpperCase()} · ${this.currentLod.toUpperCase()}`;
  }

  private applyShadeToViewport(vp: ViewportUnit, mode: ShadeMode) {
    vp.modelRoot.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        if (mode === "pbr") {
          const orig = vp.origMats.get(m);
          if (orig) m.material = orig;
        } else if (mode === "clay") {
          m.material = this.clayMat;
        } else if (mode === "wireframe") {
          m.material = this.wireMat;
        } else if (mode === "normals") {
          m.material = this.normMat;
        } else if (mode === "uv") {
          m.material = this.uvMat;
        }
      }
    });
    document.getElementById(`badge-${vp.side}`)!.textContent = `${vp.side.toUpperCase()} · ${mode.toUpperCase()} · ${this.currentLod.toUpperCase()}`;
  }

  public setMode(mode: ShadeMode) {
    this.currentMode = mode;
    this.applyShadeToViewport(this.left, mode);
    this.applyShadeToViewport(this.right, mode);
    document.querySelectorAll("#mode-bar button").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-mode") === mode);
    });
  }

  public setCameraPreset(preset: string) {
    const isFlora = this.right.asset.kind === "flora";
    const scale = isFlora ? 0.52 : 1.0;
    let pos = new THREE.Vector3(-24 * scale, 10 * scale, 32 * scale);
    let tgt = new THREE.Vector3(0, 11 * scale, 0);

    if (preset === "front") {
      pos.set(0, 11.5 * scale, 36 * scale);
      tgt.set(0, 11 * scale, 0);
    } else if (preset === "rear") {
      pos.set(24 * scale, 12 * scale, -30 * scale);
      tgt.set(0, 11 * scale, 0);
    } else if (preset === "eye") {
      pos.set(-14 * scale, 1.7, 22 * scale);
      tgt.set(1 * scale, 6.2 * scale, 0);
    } else if (preset === "closeup") {
      pos.set(-9 * scale, 14.5 * scale, 18.5 * scale);
      tgt.set(-1.5 * scale, 14.5 * scale, 4 * scale);
    } else if (preset === "top") {
      pos.set(0, 44 * scale, 10 * scale);
      tgt.set(0, 4 * scale, 0);
    }

    this.syncing = true;
    for (const vp of [this.left, this.right]) {
      vp.camera.position.copy(pos);
      vp.controls.target.copy(tgt);
      vp.controls.update();
    }
    this.syncing = false;
    document.querySelectorAll("#cam-bar button[data-cam]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-cam") === preset);
    });
  }

  private populateSelectors() {
    for (const [id, vp] of [["select-left", this.left], ["select-right", this.right]] as const) {
      const sel = document.getElementById(id) as HTMLSelectElement;
      sel.innerHTML = "";
      for (const a of LAB_CATALOG) {
        const opt = document.createElement("option");
        opt.value = a.id;
        opt.textContent = a.label;
        if (a.id === vp.asset.id) opt.selected = true;
        sel.appendChild(opt);
      }
      sel.onchange = async () => {
        const found = LAB_CATALOG.find((x) => x.id === sel.value);
        if (found) {
          vp.asset = found;
          await this.loadViewport(vp);
        }
      };
    }
  }

  public async setPair(leftId: string, rightId: string) {
    const la = LAB_CATALOG.find((x) => x.id === leftId);
    const ra = LAB_CATALOG.find((x) => x.id === rightId);
    if (la) {
      this.left.asset = la;
      (document.getElementById("select-left") as HTMLSelectElement).value = la.id;
    }
    if (ra) {
      this.right.asset = ra;
      (document.getElementById("select-right") as HTMLSelectElement).value = ra.id;
    }
    await Promise.all([this.loadViewport(this.left), this.loadViewport(this.right)]);
    this.setCameraPreset("oblique");
  }

  private bindUI() {
    document.querySelectorAll("#mode-bar button").forEach((b) => {
      b.addEventListener("click", () => this.setMode(b.getAttribute("data-mode") as ShadeMode));
    });
    document.querySelectorAll("#lod-bar button").forEach((b) => {
      b.addEventListener("click", async () => {
        this.currentLod = b.getAttribute("data-lod") as LodLevel;
        document.querySelectorAll("#lod-bar button").forEach((x) => x.classList.toggle("active", x === b));
        await Promise.all([this.loadViewport(this.left), this.loadViewport(this.right)]);
      });
    });
    document.querySelectorAll("#cam-bar button[data-cam]").forEach((b) => {
      b.addEventListener("click", () => this.setCameraPreset(b.getAttribute("data-cam")!));
    });
    document.getElementById("btn-sync")!.addEventListener("click", (e) => {
      this.syncEnabled = !this.syncEnabled;
      (e.target as HTMLElement).classList.toggle("active", this.syncEnabled);
    });
    document.getElementById("btn-ref")!.addEventListener("click", (e) => {
      this.showRef = !this.showRef;
      (e.target as HTMLElement).classList.toggle("active", this.showRef);
      document.getElementById("ref-panel")!.style.display = this.showRef ? "flex" : "none";
    });
    document.getElementById("ref-select")!.addEventListener("change", (e) => {
      const sel = e.target as HTMLSelectElement;
      (document.getElementById("ref-img") as HTMLImageElement).src = "/" + sel.value;
      document.getElementById("ref-label")!.textContent = sel.options[sel.selectedIndex].text;
    });
    document.getElementById("ref-opacity")!.addEventListener("input", (e) => {
      const v = Number((e.target as HTMLInputElement).value) / 100;
      document.getElementById("ref-panel")!.style.opacity = String(v);
    });
    document.getElementById("btn-shot")!.addEventListener("click", () => {
      this.left.renderer.render(this.left.scene, this.left.camera);
      this.right.renderer.render(this.right.scene, this.right.camera);
      const out = document.createElement("canvas");
      out.width = this.left.canvas.width + this.right.canvas.width;
      out.height = Math.max(this.left.canvas.height, this.right.canvas.height);
      const ctx = out.getContext("2d")!;
      ctx.drawImage(this.left.canvas, 0, 0);
      ctx.drawImage(this.right.canvas, this.left.canvas.width, 0);
      const a = document.createElement("a");
      a.download = `v4_lab_${this.left.asset.id}_vs_${this.right.asset.id}_${this.currentMode}.png`;
      a.href = out.toDataURL("image/png");
      a.click();
    });
    document.querySelectorAll("button[data-pair]").forEach((b) => {
      b.addEventListener("click", () => {
        const k = b.getAttribute("data-pair");
        if (k === "v3_vs_d") this.setPair("v3_baseline", "v4_exp_d");
        else if (k === "a_vs_d") this.setPair("v4_exp_a", "v4_exp_d");
        else if (k === "b_vs_c") this.setPair("v4_exp_b", "v4_exp_c");
        else if (k === "flora_term") this.setPair("v3_flora_terminalia", "v4_flora_terminalia");
        else if (k === "flora_coco") this.setPair("v3_flora_coconut", "v4_flora_coconut");
      });
    });
    window.addEventListener("keydown", (e) => {
      if (e.key === "1") this.setMode("pbr");
      else if (e.key === "2") this.setMode("clay");
      else if (e.key === "3") this.setMode("wireframe");
      else if (e.key === "4") this.setMode("normals");
      else if (e.key === "5") this.setMode("uv");
    });
  }

  private exposeAPI() {
    (window as any).__V4_LAB__ = {
      setPair: (l: string, r: string) => this.setPair(l, r),
      setMode: (m: ShadeMode) => this.setMode(m),
      setCamera: (p: string) => this.setCameraPreset(p),
      setLod: async (l: LodLevel) => {
        this.currentLod = l;
        await Promise.all([this.loadViewport(this.left), this.loadViewport(this.right)]);
      },
      captureBoth: () => {
        this.left.renderer.render(this.left.scene, this.left.camera);
        this.right.renderer.render(this.right.scene, this.right.camera);
        return {
          left: this.left.canvas.toDataURL("image/png"),
          right: this.right.canvas.toDataURL("image/png"),
          leftStats: this.left.stats,
          rightStats: this.right.stats,
        };
      },
    };
  }
}

new V4ReconstructionLab();
