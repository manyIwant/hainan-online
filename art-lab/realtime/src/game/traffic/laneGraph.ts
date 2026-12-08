import * as THREE from "three";
import type { CityManifest } from "../../city/types";
import type { BusStopDef } from "../core/types";

export interface LaneSpline {
  id: string;
  roadName: string;
  axis: "EW" | "NS";
  speedLimitMps: number;
  points: THREE.Vector3[];
  cumLen: number[];
  totalLen: number;
  closed: boolean;
}

export type SignalPhase = "EW_GREEN" | "EW_YELLOW" | "NS_GREEN" | "NS_YELLOW";

export interface IntersectionSignal {
  id: string;
  name: string;
  pos: THREE.Vector2;
  phase: SignalPhase;
  timer: number;
}

export interface LaneGraph {
  lanes: LaneSpline[];
  busLoop: LaneSpline;
  busStopS: number[]; // arc-length s along busLoop for each BusStopDef
  signals: IntersectionSignal[];
  sampleSpline: (spline: LaneSpline, s: number) => { pos: THREE.Vector3; dir: THREE.Vector3; yaw: number };
  isStoppedByRedLight: (x: number, z: number, dirX: number, dirZ: number) => boolean;
  updateSignals: (dtSec: number) => void;
}

function buildSpline(
  id: string,
  roadName: string,
  axis: "EW" | "NS",
  speedLimitMps: number,
  rawPts: Array<[number, number]>,
  rightOffsetM: number,
  closed = false
): LaneSpline {
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i < rawPts.length; i++) {
    const prev = rawPts[Math.max(0, i - 1)];
    const next = rawPts[Math.min(rawPts.length - 1, i + 1)];
    const dx = next[0] - prev[0];
    const dz = next[1] - prev[1];
    const len = Math.max(0.01, Math.hypot(dx, dz));
    // Right-hand driving normal in XZ (+Y up): (dz, -dx) points left; (-dz, dx) points right in Three.js XZ!
    const rx = -dz / len;
    const rz = dx / len;
    pts.push(new THREE.Vector3(rawPts[i][0] + rx * rightOffsetM, 2.11, rawPts[i][1] + rz * rightOffsetM));
  }
  if (closed && pts.length > 2) {
    pts.push(pts[0].clone());
  }
  const cumLen: number[] = [0];
  let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    acc += pts[i].distanceTo(pts[i - 1]);
    cumLen.push(acc);
  }
  return { id, roadName, axis, speedLimitMps, points: pts, cumLen, totalLen: Math.max(1, acc), closed };
}

export function createLaneGraph(manifest: CityManifest, busStops: BusStopDef[]): LaneGraph {
  const lanes: LaneSpline[] = [];

  // Derive traffic lanes directly from real GIS roads in city_manifest.json!
  const findRoad = (namePart: string, idPrefix?: string) =>
    manifest.roads.find(
      (r) => (idPrefix ? r.id === idPrefix : r.name.includes(namePart)) && r.points_xz.length >= 2
    );

  // 1. Guangming St Westbound (real GIS polyline osm_r89355686)
  const gmWest = findRoad("光明街", "osm_r89355686");
  if (gmWest) {
    const clipped = gmWest.points_xz.filter(([x]) => x >= 28 && x <= 380);
    if (clipped.length >= 2) {
      lanes.push(buildSpline("lane_gm_w", "光明街(西向)", "EW", 9.5, clipped, 2.2));
    }
  }
  // 2. Guangming St Eastbound (real GIS polyline osm_r190243291)
  const gmEast = findRoad("光明街", "osm_r190243291");
  if (gmEast) {
    const clipped = gmEast.points_xz.filter(([x]) => x >= 40 && x <= 380);
    if (clipped.length >= 2) {
      lanes.push(buildSpline("lane_gm_e", "光明街(东向)", "EW", 9.5, clipped, 2.2));
    }
  }
  // 3. Sanya Bay Rd Southbound -> Northbound coastal lanes
  const sybSouthPts: Array<[number, number]> = [
    [-6, -585], [14, -495], [26.2, -445.4], [32.5, -424.0], [36.0, -396.0], [64.0, -310.0], [115.0, -185.0],
  ];
  lanes.push(buildSpline("lane_syb_s", "三亚湾路(南向)", "NS", 11.5, sybSouthPts, 2.8));
  lanes.push(buildSpline("lane_syb_n", "三亚湾路(北向)", "NS", 11.5, [...sybSouthPts].reverse(), 2.8));

  // 4. Shengli Rd Northbound & Southbound (real GIS road osm_r89355697)
  const slPts: Array<[number, number]> = [
    [168, -610], [196, -482], [203.2, -448], [238, -310], [285, -140],
  ];
  lanes.push(buildSpline("lane_sl_s", "胜利路(南向)", "NS", 10.5, slPts, 2.8));
  lanes.push(buildSpline("lane_sl_n", "胜利路(北向)", "NS", 10.5, [...slPts].reverse(), 2.8));

  // 5. Closed Route 8 Coastal Bus Loop connecting all 4 signed bus stops cleanly along Guangming St <-> Sanya Bay Rd <-> Shengli Rd!
  const busLoopPts: Array<[number, number]> = [
    [232.0, -457.5],
    [215.5, -454.0], // Stop 0: 光明街东·海景公寓站
    [180.0, -449.5],
    [148.0, -443.5], // Stop 1: 光明街骑楼商业站
    [95.0, -436.5],
    [45.0, -430.5],  // Stop 2: 三亚湾路口·海风站
    [34.0, -422.0],
    [38.0, -396.0],  // Stop 3: 椰梦长廊观海站
    [58.0, -335.0],
    [76.0, -295.0],
    [130.0, -315.0],
    [224.0, -352.0],
    [208.0, -425.0],
    [212.0, -449.0],
  ];
  const busLoop = buildSpline("route_8_bus", "三亚 8路 滨海观光线", "EW", 8.2, busLoopPts, 0.0, true);

  // Compute nearest arc-length S on busLoop for each BusStopDef
  const busStopS = busStops.map((st) => {
    let bestS = 0;
    let bestD = Infinity;
    for (let s = 0; s < busLoop.totalLen; s += 2.0) {
      const p = sampleSpline(busLoop, s).pos;
      const d = Math.hypot(p.x - st.pos[0], p.z - st.pos[2]);
      if (d < bestD) {
        bestD = d;
        bestS = s;
      }
    }
    return bestS;
  });

  // Two synchronized real signalized intersections
  const signals: IntersectionSignal[] = [
    { id: "sig_shengli", name: "光明街×胜利路", pos: new THREE.Vector2(203.2, -448.0), phase: "EW_GREEN", timer: 0 },
    { id: "sig_sanyabay", name: "光明街×三亚湾路", pos: new THREE.Vector2(29.8, -426.1), phase: "NS_GREEN", timer: 0 },
  ];

  function sampleSpline(spline: LaneSpline, rawS: number) {
    const s = spline.closed
      ? ((rawS % spline.totalLen) + spline.totalLen) % spline.totalLen
      : Math.max(0, Math.min(spline.totalLen - 0.01, rawS));
    let i = 0;
    while (i < spline.cumLen.length - 2 && spline.cumLen[i + 1] < s) i++;
    const segStart = spline.cumLen[i];
    const segEnd = spline.cumLen[i + 1];
    const f = segEnd > segStart ? (s - segStart) / (segEnd - segStart) : 0;
    const p0 = spline.points[i];
    const p1 = spline.points[i + 1];
    const pos = new THREE.Vector3().lerpVectors(p0, p1, f);
    const dir = new THREE.Vector3().subVectors(p1, p0).normalize();
    const yaw = Math.atan2(dir.x, dir.z);
    return { pos, dir, yaw };
  }

  function isStoppedByRedLight(x: number, z: number, dirX: number, dirZ: number): boolean {
    const movingEW = Math.abs(dirX) > Math.abs(dirZ);
    for (const sig of signals) {
      const dx = sig.pos.x - x;
      const dz = sig.pos.y - z;
      const dist = Math.hypot(dx, dz);
      // Only stop right before the stop-bar (7m..18m approaching intersection)
      if (dist > 7.5 && dist < 18.5) {
        const approaching = dx * dirX + dz * dirZ > 0.5;
        if (!approaching) continue;
        if (movingEW && (sig.phase === "NS_GREEN" || sig.phase === "NS_YELLOW")) return true;
        if (!movingEW && (sig.phase === "EW_GREEN" || sig.phase === "EW_YELLOW")) return true;
      }
    }
    return false;
  }

  function updateSignals(dtSec: number) {
    const durations: Record<SignalPhase, number> = {
      EW_GREEN: 13.0,
      EW_YELLOW: 2.5,
      NS_GREEN: 13.0,
      NS_YELLOW: 2.5,
    };
    const nextMap: Record<SignalPhase, SignalPhase> = {
      EW_GREEN: "EW_YELLOW",
      EW_YELLOW: "NS_GREEN",
      NS_GREEN: "NS_YELLOW",
      NS_YELLOW: "EW_GREEN",
    };
    for (const sig of signals) {
      sig.timer += dtSec;
      if (sig.timer >= durations[sig.phase]) {
        sig.timer = 0;
        sig.phase = nextMap[sig.phase];
      }
    }
  }

  return {
    lanes,
    busLoop,
    busStopS,
    signals,
    sampleSpline,
    isStoppedByRedLight,
    updateSignals,
  };
}
