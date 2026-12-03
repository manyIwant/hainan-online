import * as THREE from "three";

export interface CalibrationRigOptions {
  sphereRadius?: number;
  sphereSpacing?: number;
  sphereCenterY?: number;
  includeHuman?: boolean;
  includeVehicle?: boolean;
  humanPosition?: [number, number, number];
  vehiclePosition?: [number, number, number];
}

export function createCalibrationSpheres(options: CalibrationRigOptions = {}): THREE.Group {
  const r = options.sphereRadius ?? 0.35;
  const spacing = options.sphereSpacing ?? 1.05;
  const cy = options.sphereCenterY ?? r;
  const group = new THREE.Group();
  group.name = "CalibrationSpheres";

  const geo = new THREE.SphereGeometry(r, 64, 48);

  const specs: Array<{ name: string; linearRgb: [number, number, number]; roughness: number; metalness: number; x: number }> = [
    { name: "Sphere_Gray18", linearRgb: [0.18, 0.18, 0.18], roughness: 0.85, metalness: 0.0, x: -1.5 * spacing },
    { name: "Sphere_White85", linearRgb: [0.85, 0.85, 0.85], roughness: 0.85, metalness: 0.0, x: -0.5 * spacing },
    { name: "Sphere_Black04", linearRgb: [0.04, 0.04, 0.04], roughness: 0.85, metalness: 0.0, x: 0.5 * spacing },
    { name: "Sphere_Chrome", linearRgb: [0.95, 0.95, 0.95], roughness: 0.02, metalness: 1.0, x: 1.5 * spacing },
  ];

  for (const s of specs) {
    const color = new THREE.Color().setRGB(s.linearRgb[0], s.linearRgb[1], s.linearRgb[2], THREE.LinearSRGBColorSpace);
    const mat = new THREE.MeshStandardMaterial({
      name: `Mat_${s.name}`,
      color,
      roughness: s.roughness,
      metalness: s.metalness,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = s.name;
    mesh.position.set(s.x, cy, 0);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
  }

  return group;
}

/**
 * 1.75m exact height human figure proxy (feet at y=0, crown at y=1.75).
 */
export function createHumanProxy(): THREE.Group {
  const group = new THREE.Group();
  group.name = "HumanProxy_175cm";

  const bodyColor = new THREE.Color().setRGB(0.32, 0.34, 0.38, THREE.LinearSRGBColorSpace);
  const headColor = new THREE.Color().setRGB(0.55, 0.48, 0.42, THREE.LinearSRGBColorSpace);
  const bodyMat = new THREE.MeshStandardMaterial({ color: bodyColor, roughness: 0.75, metalness: 0.0 });
  const headMat = new THREE.MeshStandardMaterial({ color: headColor, roughness: 0.65, metalness: 0.0 });

  // Legs: 0.0 -> 0.86m (radius 0.075m)
  const legGeo = new THREE.CylinderGeometry(0.068, 0.055, 0.86, 20);
  for (const sx of [-0.1, 0.1]) {
    const leg = new THREE.Mesh(legGeo, bodyMat);
    leg.position.set(sx, 0.43, 0);
    leg.castShadow = true;
    leg.receiveShadow = true;
    group.add(leg);
  }

  // Torso: 0.86 -> 1.44m (height 0.58m)
  const torsoGeo = new THREE.BoxGeometry(0.4, 0.58, 0.22);
  const torso = new THREE.Mesh(torsoGeo, bodyMat);
  torso.position.set(0, 1.15, 0);
  torso.castShadow = true;
  torso.receiveShadow = true;
  group.add(torso);

  // Arms: shoulder 1.40m down to 0.82m
  const armGeo = new THREE.CylinderGeometry(0.048, 0.04, 0.58, 16);
  for (const sx of [-0.26, 0.26]) {
    const arm = new THREE.Mesh(armGeo, bodyMat);
    arm.position.set(sx, 1.11, 0);
    arm.castShadow = true;
    arm.receiveShadow = true;
    group.add(arm);
  }

  // Neck: 1.44 -> 1.51m
  const neckGeo = new THREE.CylinderGeometry(0.05, 0.055, 0.07, 16);
  const neck = new THREE.Mesh(neckGeo, headMat);
  neck.position.set(0, 1.475, 0);
  neck.castShadow = true;
  neck.receiveShadow = true;
  group.add(neck);

  // Head: sphere radius 0.12m centered at y = 1.63m -> top exactly at 1.75m
  const headGeo = new THREE.SphereGeometry(0.12, 24, 18);
  const head = new THREE.Mesh(headGeo, headMat);
  head.position.set(0, 1.63, 0);
  head.castShadow = true;
  head.receiveShadow = true;
  group.add(head);

  return group;
}

/**
 * 4.6m length standard sedan vehicle proxy (wheels resting at y=0).
 */
export function createVehicleProxy(): THREE.Group {
  const group = new THREE.Group();
  group.name = "VehicleProxy_460cm";

  const paintMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setRGB(0.65, 0.67, 0.7, THREE.LinearSRGBColorSpace),
    roughness: 0.28,
    metalness: 0.6,
  });
  const glassMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setRGB(0.05, 0.07, 0.09, THREE.LinearSRGBColorSpace),
    roughness: 0.08,
    metalness: 0.2,
  });
  const tireMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setRGB(0.03, 0.03, 0.03, THREE.LinearSRGBColorSpace),
    roughness: 0.88,
    metalness: 0.0,
  });

  // Lower body: 4.6m long (Z), 1.84m wide (X), 0.72m tall
  const body = new THREE.Mesh(new THREE.BoxGeometry(1.84, 0.72, 4.6), paintMat);
  body.position.set(0, 0.62, 0);
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  // Cabin: 2.3m long, 1.56m wide, 0.56m tall
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.56, 2.3), glassMat);
  cabin.position.set(0, 1.24, -0.15);
  cabin.castShadow = true;
  cabin.receiveShadow = true;
  group.add(cabin);

  // Wheels: radius 0.34m
  const wheelGeo = new THREE.CylinderGeometry(0.34, 0.34, 0.24, 24);
  wheelGeo.rotateZ(Math.PI / 2);
  for (const wx of [-0.86, 0.86]) {
    for (const wz of [-1.42, 1.42]) {
      const wheel = new THREE.Mesh(wheelGeo, tireMat);
      wheel.position.set(wx, 0.34, wz);
      wheel.castShadow = true;
      wheel.receiveShadow = true;
      group.add(wheel);
    }
  }

  return group;
}

export function createCalibrationRig(options: CalibrationRigOptions = {}): THREE.Group {
  const rig = new THREE.Group();
  rig.name = "CalibrationRig";

  const spheres = createCalibrationSpheres(options);
  rig.add(spheres);

  if (options.includeHuman !== false) {
    const human = createHumanProxy();
    const hp = options.humanPosition ?? [2.5, 0, 0];
    human.position.set(hp[0], hp[1], hp[2]);
    rig.add(human);
  }

  if (options.includeVehicle) {
    const vehicle = createVehicleProxy();
    const vp = options.vehiclePosition ?? [-3.6, 0, -1.2];
    vehicle.position.set(vp[0], vp[1], vp[2]);
    rig.add(vehicle);
  }

  return rig;
}
