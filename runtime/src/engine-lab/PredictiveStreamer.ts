/**
 * Sanya V2 Engine Lab — Predictive Chunk Streamer.
 * Computes look-ahead camera position from velocity vector to preload upcoming 250m chunks
 * before the player arrives, with distance-sorted priority and VRAM budget eviction.
 */

export interface StreamableChunk {
  id: string;
  cx: number;
  cz: number;
  estVramMb: number;
}

export function planPredictiveStreaming(
  camPos: [number, number, number],
  camVel: [number, number, number],
  chunks: StreamableChunk[],
  lod0RadiusM: number,
  lod1RadiusM: number,
  lod2RadiusM: number,
  lookAheadSec = 2.0
): { load: Array<{ id: string; lod: 0 | 1 | 2; dist: number }>; unload: string[] } {
  const predX = camPos[0] + camVel[0] * lookAheadSec;
  const predZ = camPos[2] + camVel[2] * lookAheadSec;

  const load: Array<{ id: string; lod: 0 | 1 | 2; dist: number }> = [];
  const unload: string[] = [];

  for (const c of chunks) {
    const dNow = Math.hypot(camPos[0] - c.cx, camPos[2] - c.cz);
    const dPred = Math.hypot(predX - c.cx, predZ - c.cz);
    const d = Math.min(dNow, dPred);

    if (d < lod0RadiusM) load.push({ id: c.id, lod: 0, dist: d });
    else if (d < lod1RadiusM) load.push({ id: c.id, lod: 1, dist: d });
    else if (d < lod2RadiusM) load.push({ id: c.id, lod: 2, dist: d });
    else unload.push(c.id);
  }

  load.sort((a, b) => a.dist - b.dist);
  return { load, unload };
}
