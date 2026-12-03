/**
 * Hainan Online — Animated Tropical South China Sea & Sanya River Water Shader.
 *
 * Renders realistic Sanya Bay shallow turquoise -> deep cobalt ocean gradient,
 * dual-scale animated wave normals, Fresnel sky reflection, and crisp solar specular shimmer.
 */
import * as THREE from "three";

export class TropicalWater {
  public readonly mesh: THREE.Mesh;
  private readonly mat: THREE.ShaderMaterial;

  constructor(scene: THREE.Scene) {
    const geom = new THREE.PlaneGeometry(8000, 8000, 48, 48);
    geom.rotateX(-Math.PI / 2);

    this.mat = new THREE.ShaderMaterial({
      transparent: true,
      uniforms: {
        uTime: { value: 0 },
        uSunDir: { value: new THREE.Vector3(-0.48, 0.74, -0.46).normalize() },
        uSunColor: { value: new THREE.Color(0xfff5dc) },
        uSkyColor: { value: new THREE.Color(0x6ebae8) },
        uShallowColor: { value: new THREE.Color(0x1da8a4) },
        uDeepColor: { value: new THREE.Color(0x063d5c) },
        uFogColor: { value: new THREE.Color(0xcde5f2) },
        uFogDensity: { value: 0.00024 },
      },
      vertexShader: `
        uniform float uTime;
        varying vec3 vWorldPos;
        varying float vWave;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          float w1 = sin(wp.x * 0.065 + uTime * 1.15) * cos(wp.z * 0.055 - uTime * 0.85) * 0.14;
          float w2 = sin((wp.x * 0.15 - wp.z * 0.12) + uTime * 1.8) * 0.05;
          wp.y += w1 + w2;
          vWorldPos = wp.xyz;
          vWave = w1 + w2;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform vec3 uSunDir;
        uniform vec3 uSunColor;
        uniform vec3 uSkyColor;
        uniform vec3 uShallowColor;
        uniform vec3 uDeepColor;
        uniform vec3 uFogColor;
        uniform float uFogDensity;
        varying vec3 vWorldPos;
        varying float vWave;

        vec3 waveNormal(vec2 p, float t) {
          float dx = cos(p.x * 0.08 + t * 1.3) * 0.055 + cos(p.x * 0.24 - p.y * 0.19 + t * 2.1) * 0.032
                   + cos(p.x * 0.62 + p.y * 0.51 - t * 2.9) * 0.014;
          float dz = -sin(p.y * 0.075 - t * 1.1) * 0.055 - sin(p.x * 0.19 + p.y * 0.26 + t * 1.9) * 0.032
                   + sin(p.x * 0.48 - p.y * 0.66 + t * 2.7) * 0.014;
          return normalize(vec3(-dx, 1.0, -dz));
        }

        void main() {
          vec3 N = waveNormal(vWorldPos.xz, uTime);
          vec3 V = normalize(cameraPosition - vWorldPos);
          vec3 L = normalize(uSunDir);

          // Shallow-to-deep Sanya Bay turquoise gradient near beach & Phoenix Island
          float coastProx = smoothstep(-950.0, 220.0, vWorldPos.x) * smoothstep(750.0, -550.0, vWorldPos.z);
          vec3 waterCol = mix(uDeepColor, uShallowColor, clamp(coastProx * 0.85 + 0.12, 0.0, 1.0));

          float fresnel = pow(1.0 - max(dot(N, V), 0.0), 4.0);
          vec3 col = mix(waterCol, uSkyColor, clamp(0.16 + fresnel * 0.72, 0.0, 0.90));

          // Crisp sunlit sparkle & golden sunset path across Sanya Bay
          vec3 H = normalize(L + V);
          float specBroad = pow(max(dot(N, H), 0.0), 48.0) * 0.45;
          float specSharp = pow(max(dot(N, H), 0.0), 320.0) * 2.1;
          col += uSunColor * (specBroad + specSharp);

          // Subtle wave crest foam hint
          col += vec3(0.88, 0.96, 0.98) * smoothstep(0.13, 0.21, vWave) * 0.18;

          // Distance atmospheric fog blend
          float dist = length(cameraPosition - vWorldPos);
          float fogFactor = 1.0 - exp(-pow(dist * uFogDensity, 2.0));
          col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));

          gl_FragColor = vec4(col, 0.93);
        }
      `,
    });

    this.mesh = new THREE.Mesh(geom, this.mat);
    this.mesh.position.set(-200, 0.05, 100);
    this.mesh.renderOrder = 2;
    scene.add(this.mesh);
  }

  public syncLighting(sunDir: THREE.Vector3, sunCol: THREE.Color, preset: string) {
    this.mat.uniforms.uSunDir.value.copy(sunDir);
    this.mat.uniforms.uSunColor.value.copy(sunCol);
    if (preset === "phoenix_sunset") {
      this.mat.uniforms.uSkyColor.value.setHex(0xe89262);
      this.mat.uniforms.uShallowColor.value.setHex(0x286f78);
      this.mat.uniforms.uDeepColor.value.setHex(0x0c2844);
      this.mat.uniforms.uFogColor.value.setHex(0xdc9a76);
      this.mat.uniforms.uFogDensity.value = 0.00029;
    } else if (preset === "old_town_afternoon") {
      this.mat.uniforms.uSkyColor.value.setHex(0x8bc2e5);
      this.mat.uniforms.uShallowColor.value.setHex(0x1f9f9c);
      this.mat.uniforms.uDeepColor.value.setHex(0x083b59);
      this.mat.uniforms.uFogColor.value.setHex(0xdcd3c8);
      this.mat.uniforms.uFogDensity.value = 0.00026;
    } else {
      this.mat.uniforms.uSkyColor.value.setHex(0x6ebae8);
      this.mat.uniforms.uShallowColor.value.setHex(0x1da8a4);
      this.mat.uniforms.uDeepColor.value.setHex(0x063d5c);
      this.mat.uniforms.uFogColor.value.setHex(0xcde5f2);
      this.mat.uniforms.uFogDensity.value = 0.00024;
    }
  }

  public update(elapsedSec: number) {
    this.mat.uniforms.uTime.value = elapsedSec;
  }
}
