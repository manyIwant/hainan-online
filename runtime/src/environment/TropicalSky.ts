/**
 * Hainan Online — Physical Tropical Sky, Sun Lighting & CC0 Poly Haven HDRI IBL System.
 *
 * Presets tailored to Sanya's South China Sea tropical latitude (18.24°N):
 *  - tropical_sunny: Bright overhead coastal sun, crisp azure sky, clear turquoise water light
 *  - phoenix_sunset: Dramatic golden-hour low western sun over Sanya Bay & Phoenix Island
 *  - old_town_afternoon: Warm tropical late-afternoon directional shadows along Jiefang Road
 */
import * as THREE from "three";
import { RGBELoader } from "three/examples/jsm/loaders/RGBELoader.js";

export type LightingPreset = "tropical_sunny" | "phoenix_sunset" | "old_town_afternoon";

export class TropicalSky {
  public readonly sunLight: THREE.DirectionalLight;
  public readonly hemiLight: THREE.HemisphereLight;
  public readonly sunDirection = new THREE.Vector3(0.5, 0.7, 0.4).normalize();
  public readonly sunColor = new THREE.Color(0xfff5e0);

  private readonly scene: THREE.Scene;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly pmrem: THREE.PMREMGenerator;
  private readonly rgbeLoader = new RGBELoader();
  private readonly envCache = new Map<string, THREE.Texture>();
  private skyDome: THREE.Mesh;
  private skyMat: THREE.ShaderMaterial;

  constructor(scene: THREE.Scene, renderer: THREE.WebGLRenderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.pmrem.compileEquirectangularShader();

    this.sunLight = new THREE.DirectionalLight(0xfff5e2, 3.6);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.sunLight.shadow.camera.near = 20;
    this.sunLight.shadow.camera.far = 2600;
    const d = 880;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.0005;
    this.sunLight.shadow.normalBias = 0.08;
    scene.add(this.sunLight, this.sunLight.target);

    this.hemiLight = new THREE.HemisphereLight(0x8ec9f5, 0xc9b592, 0.95);
    scene.add(this.hemiLight);

    // Physical gradient tropical sky dome with sun disc & horizon atmospheric scattering
    this.skyMat = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTopColor: { value: new THREE.Color(0x1f6fb8) },
        uMidColor: { value: new THREE.Color(0x7ac3ec) },
        uHorizonColor: { value: new THREE.Color(0xdaf0fa) },
        uSunDir: { value: this.sunDirection.clone() },
        uSunColor: { value: new THREE.Color(0xfff4d6) },
      },
      vertexShader: `
        varying vec3 vWorldDir;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldDir = normalize(position);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform vec3 uTopColor;
        uniform vec3 uMidColor;
        uniform vec3 uHorizonColor;
        uniform vec3 uSunDir;
        uniform vec3 uSunColor;
        varying vec3 vWorldDir;
        void main() {
          vec3 dir = normalize(vWorldDir);
          float h = clamp(dir.y, 0.0, 1.0);
          vec3 sky = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.28, h));
          sky = mix(sky, uTopColor, smoothstep(0.22, 0.85, h));
          float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
          sky += uSunColor * pow(sunDot, 12.0) * 0.35;
          sky += uSunColor * pow(sunDot, 220.0) * 1.4;
          gl_FragColor = vec4(sky, 1.0);
        }
      `,
    });
    this.skyDome = new THREE.Mesh(new THREE.SphereGeometry(5200, 32, 20), this.skyMat);
    scene.add(this.skyDome);
  }

  public async applyPreset(preset: LightingPreset) {
    let hdriFile = "/assets/textures/hdri/tropical_sunny.hdr";
    if (preset === "tropical_sunny") {
      this.sunDirection.set(-0.48, 0.74, -0.46).normalize();
      this.sunColor.setHex(0xfff6e5);
      this.sunLight.intensity = 3.8;
      this.hemiLight.color.setHex(0x88c8f7);
      this.hemiLight.groundColor.setHex(0xcab692);
      this.hemiLight.intensity = 1.05;
      this.skyMat.uniforms.uTopColor.value.setHex(0x1b66b5);
      this.skyMat.uniforms.uMidColor.value.setHex(0x75bfe9);
      this.skyMat.uniforms.uHorizonColor.value.setHex(0xd8eef8);
      this.skyMat.uniforms.uSunColor.value.setHex(0xfff5d8);
      this.scene.fog = new THREE.FogExp2(0xcde5f2, 0.00024);
      this.renderer.toneMappingExposure = 1.08;
    } else if (preset === "phoenix_sunset") {
      hdriFile = "/assets/textures/hdri/phoenix_sunset.hdr";
      // Low golden western sun glowing directly behind Phoenix Island over Sanya Bay!
      this.sunDirection.set(-0.88, 0.22, 0.42).normalize();
      this.sunColor.setHex(0xff9b4a);
      this.sunLight.intensity = 4.4;
      this.hemiLight.color.setHex(0xf29f6d);
      this.hemiLight.groundColor.setHex(0x4b3b4e);
      this.hemiLight.intensity = 0.85;
      this.skyMat.uniforms.uTopColor.value.setHex(0x213563);
      this.skyMat.uniforms.uMidColor.value.setHex(0xd67458);
      this.skyMat.uniforms.uHorizonColor.value.setHex(0xffbd73);
      this.skyMat.uniforms.uSunColor.value.setHex(0xffd280);
      this.scene.fog = new THREE.FogExp2(0xdc9a76, 0.00029);
      this.renderer.toneMappingExposure = 1.12;
    } else {
      // old_town_afternoon
      this.sunDirection.set(-0.74, 0.50, 0.45).normalize();
      this.sunColor.setHex(0xffe1b5);
      this.sunLight.intensity = 3.6;
      this.hemiLight.color.setHex(0x9bc7e8);
      this.hemiLight.groundColor.setHex(0xb89a78);
      this.hemiLight.intensity = 0.95;
      this.skyMat.uniforms.uTopColor.value.setHex(0x2c6ca8);
      this.skyMat.uniforms.uMidColor.value.setHex(0x92bfe0);
      this.skyMat.uniforms.uHorizonColor.value.setHex(0xeddac0);
      this.skyMat.uniforms.uSunColor.value.setHex(0xffe0a8);
      this.scene.fog = new THREE.FogExp2(0xdcd3c8, 0.00026);
      this.renderer.toneMappingExposure = 1.06;
    }

    this.sunLight.color.copy(this.sunColor);
    this.sunLight.position.copy(this.sunDirection).multiplyScalar(1100);
    this.sunLight.target.position.set(-120, 0, 40);
    this.skyMat.uniforms.uSunDir.value.copy(this.sunDirection);

    // Load & cache CC0 Poly Haven HDRI for physical PBR IBL reflections.
    // Guard against Three.js r170 DataTextureLoader.load() missing-return bug where a non-HDRI
    // response (HTML 404 or Git LFS pointer) causes `texData` to be undefined -> `reading 'image'`.
    try {
      let envTex = this.envCache.get(hdriFile);
      if (!envTex) {
        const res = await fetch(hdriFile);
        if (!res.ok) throw new Error(`HTTP ${res.status} loading ${hdriFile}`);
        const buf = await res.arrayBuffer();
        const header = new TextDecoder("ascii").decode(new Uint8Array(buf.slice(0, 16)));
        if (!header.startsWith("#?RADIANCE") && !header.startsWith("#?RGBE")) {
          throw new Error(`Invalid HDRI magic header (${header.slice(0, 12)}) — LFS pointer or HTML fallback`);
        }
        const texData = this.rgbeLoader.parse(buf);
        if (!texData || !texData.data) throw new Error("RGBELoader.parse returned empty data");
        const hdr = new THREE.DataTexture(texData.data as any, texData.width, texData.height, THREE.RGBAFormat, texData.type);
        hdr.mapping = THREE.EquirectangularReflectionMapping;
        hdr.needsUpdate = true;
        envTex = this.pmrem.fromEquirectangular(hdr).texture;
        hdr.dispose();
        this.envCache.set(hdriFile, envTex);
      }
      this.scene.environment = envTex;
      this.scene.environmentIntensity = preset === "phoenix_sunset" ? 0.85 : 0.72;
    } catch (err) {
      console.warn("[TropicalSky] HDRI IBL fallback active:", err);
      this.scene.environment = null;
    }
  }

  public updateCenter(camPos: THREE.Vector3) {
    this.skyDome.position.set(camPos.x, 0, camPos.z);
  }
}
