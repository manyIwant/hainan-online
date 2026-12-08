import type { SurfaceMaterial } from "../core/types";

export interface SpatialAudioSystem {
  isUnlocked: boolean;
  unlock: () => void;
  setVolume: (vol: number, muted: boolean) => void;
  playFootstep: (surface: SurfaceMaterial) => void;
  playChime: (kind: "interact" | "photo" | "cash" | "bus" | "quest") => void;
  update: (params: {
    dtSec: number;
    coastSdf: number;
    insideInterior: boolean;
    isRaining: boolean;
    playerSpeed: number;
    surface: SurfaceMaterial;
    vehicleKind: string | null;
    vehicleSpeed: number;
    distToMusicStage: number;
    musicActive: boolean;
    hour: number;
  }) => void;
  getDebugState: () => { unlocked: boolean; interiorMuffle: number; surfGain: number; rainGain: number; trafficGain: number };
  dispose: () => void;
}

export function createSpatialAudioSystem(): SpatialAudioSystem {
  let ctx: AudioContext | null = null;
  let masterGain: GainNode | null = null;
  let outdoorFilter: BiquadFilterNode | null = null;
  let surfGain: GainNode | null = null;
  let rainGain: GainNode | null = null;
  let trafficGain: GainNode | null = null;
  let indoorHumGain: GainNode | null = null;
  let engineOsc: OscillatorNode | null = null;
  let engineGain: GainNode | null = null;

  let unlocked = false;
  let volume = 0.55;
  let muted = false;
  let stepAccum = 0;
  let musicNoteAccum = 0;
  let musicStepIdx = 0;
  let birdAccum = 3.0;
  let currentMuffle = 0;
  let lastSurf = 0;
  let lastRain = 0;
  let lastTraffic = 0;

  function makeNoiseBuffer(ac: AudioContext, seconds = 3): AudioBuffer {
    const len = ac.sampleRate * seconds;
    const buf = ac.createBuffer(1, len, ac.sampleRate);
    const data = buf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.997 * b0 + white * 0.029;
      b1 = 0.985 * b1 + white * 0.032;
      b2 = 0.950 * b2 + white * 0.048;
      data[i] = Math.max(-1, Math.min(1, (b0 + b1 + b2 + white * 0.08) * 1.4));
    }
    return buf;
  }

  function initAudioGraph() {
    if (ctx) return;
    const AC = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AC) return;
    try {
      ctx = new AC();
      masterGain = ctx.createGain();
      masterGain.gain.value = muted ? 0 : volume;
      masterGain.connect(ctx.destination);

      // Outdoor low-pass filter simulates authentic indoor/outdoor acoustic transition!
      outdoorFilter = ctx.createBiquadFilter();
      outdoorFilter.type = "lowpass";
      outdoorFilter.frequency.value = 16000;
      outdoorFilter.connect(masterGain);

      const noiseBuf = makeNoiseBuffer(ctx, 4);

      // 1. Sanya Bay Ocean Surf (warm low-mid wave wash)
      const surfSrc = ctx.createBufferSource();
      surfSrc.buffer = noiseBuf;
      surfSrc.loop = true;
      const surfBp = ctx.createBiquadFilter();
      surfBp.type = "bandpass";
      surfBp.frequency.value = 280;
      surfBp.Q.value = 0.7;
      surfGain = ctx.createGain();
      surfGain.gain.value = 0.0;
      surfSrc.connect(surfBp).connect(surfGain).connect(outdoorFilter);
      surfSrc.start();

      // 2. Tropical Rain Shower (crisp upper-mid rain pattering)
      const rainSrc = ctx.createBufferSource();
      rainSrc.buffer = noiseBuf;
      rainSrc.loop = true;
      const rainHp = ctx.createBiquadFilter();
      rainHp.type = "bandpass";
      rainHp.frequency.value = 1650;
      rainHp.Q.value = 0.55;
      rainGain = ctx.createGain();
      rainGain.gain.value = 0.0;
      rainSrc.connect(rainHp).connect(rainGain).connect(outdoorFilter);
      rainSrc.start();

      // 3. Urban Street Traffic & Palm Wind Ambience
      const trafSrc = ctx.createBufferSource();
      trafSrc.buffer = noiseBuf;
      trafSrc.loop = true;
      const trafLp = ctx.createBiquadFilter();
      trafLp.type = "lowpass";
      trafLp.frequency.value = 210;
      trafficGain = ctx.createGain();
      trafficGain.gain.value = 0.0;
      trafSrc.connect(trafLp).connect(trafficGain).connect(outdoorFilter);
      trafSrc.start();

      // 4. Warm Indoor Cafe/Shop Air-Con Hum (only audible inside G4 interiors!)
      const inSrc = ctx.createBufferSource();
      inSrc.buffer = noiseBuf;
      inSrc.loop = true;
      const inLp = ctx.createBiquadFilter();
      inLp.type = "lowpass";
      inLp.frequency.value = 340;
      indoorHumGain = ctx.createGain();
      indoorHumGain.gain.value = 0.0;
      inSrc.connect(inLp).connect(indoorHumGain).connect(masterGain);
      inSrc.start();

      // 5. Player Vehicle Engine / Electric Motor Synth
      engineOsc = ctx.createOscillator();
      engineOsc.type = "triangle";
      engineOsc.frequency.value = 65;
      const engFilter = ctx.createBiquadFilter();
      engFilter.type = "lowpass";
      engFilter.frequency.value = 260;
      engineGain = ctx.createGain();
      engineGain.gain.value = 0.0;
      engineOsc.connect(engFilter).connect(engineGain).connect(masterGain);
      engineOsc.start();

      unlocked = ctx.state === "running";
    } catch {
      ctx = null;
    }
  }

  function unlock() {
    initAudioGraph();
    if (ctx && ctx.state === "suspended") {
      ctx.resume().then(() => {
        unlocked = true;
      }).catch(() => {});
    } else if (ctx) {
      unlocked = true;
    }
  }

  function playTone(freq: number, dur: number, vol: number, type: OscillatorType = "sine", dest?: AudioNode) {
    if (!ctx || !masterGain || muted || ctx.state !== "running") return;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, ctx.currentTime);
    g.gain.setValueAtTime(vol, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + dur);
    osc.connect(g).connect(dest || masterGain);
    osc.start();
    osc.stop(ctx.currentTime + dur + 0.02);
  }

  function playFootstep(surface: SurfaceMaterial) {
    if (!ctx || !masterGain || muted || ctx.state !== "running") return;
    const cfg: Record<SurfaceMaterial, { f: number; dur: number; v: number; type: OscillatorType }> = {
      asphalt: { f: 135, dur: 0.055, v: 0.05, type: "triangle" },
      paver: { f: 175, dur: 0.05, v: 0.055, type: "triangle" },
      interior_tile: { f: 240, dur: 0.045, v: 0.06, type: "sine" },
      wood: { f: 118, dur: 0.07, v: 0.065, type: "triangle" },
      sand: { f: 92, dur: 0.085, v: 0.035, type: "sine" },
      grass: { f: 105, dur: 0.07, v: 0.03, type: "sine" },
    };
    const c = cfg[surface];
    playTone(c.f * (0.92 + Math.random() * 0.16), c.dur, c.v, c.type);
  }

  function playChime(kind: "interact" | "photo" | "cash" | "bus" | "quest") {
    if (!ctx || !masterGain || muted || ctx.state !== "running") return;
    if (kind === "photo") {
      playTone(1200, 0.035, 0.09, "square");
      setTimeout(() => playTone(820, 0.05, 0.06, "triangle"), 45);
    } else if (kind === "cash") {
      playTone(880, 0.09, 0.08, "sine");
      setTimeout(() => playTone(1318, 0.16, 0.08, "sine"), 80);
    } else if (kind === "quest") {
      playTone(523, 0.12, 0.09, "triangle");
      setTimeout(() => playTone(659, 0.12, 0.09, "triangle"), 100);
      setTimeout(() => playTone(784, 0.24, 0.10, "triangle"), 200);
    } else if (kind === "bus") {
      playTone(587, 0.15, 0.07, "sine");
      setTimeout(() => playTone(440, 0.22, 0.07, "sine"), 150);
    } else {
      playTone(620, 0.07, 0.06, "sine");
    }
  }

  const pentatonic = [261.6, 293.7, 329.6, 392.0, 440.0, 523.3, 392.0, 329.6];

  return {
    get isUnlocked() {
      return unlocked;
    },
    unlock,
    setVolume(vol: number, isMuted: boolean) {
      volume = Math.max(0, Math.min(1, vol));
      muted = isMuted;
      if (masterGain && ctx) {
        masterGain.gain.setTargetAtTime(muted ? 0 : volume, ctx.currentTime, 0.08);
      }
    },
    playFootstep,
    playChime,
    update(p) {
      const wavePulse = 0.72 + 0.28 * Math.sin(performance.now() * 0.00085);
      // Spatial attenuation by real distance to Sanya Bay coastline SDF!
      const coastFactor = Math.max(0, Math.min(1, 1 - Math.max(0, p.coastSdf - 6) / 140));
      const urbanFactor = Math.max(0.15, Math.min(1, (p.coastSdf - 15) / 85));

      currentMuffle += ((p.insideInterior ? 1 : 0) - currentMuffle) * Math.min(1, p.dtSec * 6);
      lastSurf = coastFactor * 0.24 * wavePulse;
      lastRain = p.isRaining ? 0.20 : 0.0;
      lastTraffic = urbanFactor * (p.hour >= 23 || p.hour < 6 ? 0.05 : 0.12);

      if (ctx && ctx.state === "running" && outdoorFilter && surfGain && rainGain && trafficGain && indoorHumGain && engineOsc && engineGain) {
        const now = ctx.currentTime;
        // Indoor/outdoor low-pass acoustic filter transition!
        const cutoff = 16000 * (1 - currentMuffle) + 520 * currentMuffle;
        outdoorFilter.frequency.setTargetAtTime(cutoff, now, 0.12);
        surfGain.gain.setTargetAtTime(lastSurf, now, 0.15);
        rainGain.gain.setTargetAtTime(lastRain, now, 0.2);
        trafficGain.gain.setTargetAtTime(lastTraffic, now, 0.15);
        indoorHumGain.gain.setTargetAtTime(currentMuffle * 0.06, now, 0.15);

        // Vehicle motor/engine pitch & level
        if (p.vehicleKind && p.vehicleKind !== "bicycle") {
          const baseFreq = p.vehicleKind === "scooter" ? 130 : p.vehicleKind === "bus" ? 52 : p.vehicleKind === "yacht" ? 48 : 70;
          engineOsc.frequency.setTargetAtTime(baseFreq + Math.abs(p.vehicleSpeed) * 6.5, now, 0.08);
          engineGain.gain.setTargetAtTime(0.055 + Math.min(0.06, Math.abs(p.vehicleSpeed) * 0.004), now, 0.08);
        } else {
          engineGain.gain.setTargetAtTime(0.0, now, 0.1);
        }

        // Material-aware footsteps while walking/jogging
        if (!p.vehicleKind && p.playerSpeed > 0.6) {
          stepAccum += p.dtSec * p.playerSpeed;
          if (stepAccum >= 1.55) {
            stepAccum = 0;
            playFootstep(p.surface);
          }
        }

        // Daytime coastal bird chirps near palms/coast
        if (!p.insideInterior && !p.isRaining && p.hour >= 6.5 && p.hour <= 18.0 && p.coastSdf < 120) {
          birdAccum -= p.dtSec;
          if (birdAccum <= 0) {
            birdAccum = 4.5 + Math.random() * 5.0;
            playTone(2150 + Math.random() * 550, 0.07, 0.022, "sine", outdoorFilter);
            setTimeout(() => playTone(2500 + Math.random() * 450, 0.06, 0.018, "sine", outdoorFilter || undefined), 90);
          }
        }

        // Sunset Beach Acoustic Music Session spatial arpeggio!
        if (p.musicActive && p.distToMusicStage < 68) {
          musicNoteAccum += p.dtSec;
          if (musicNoteAccum >= 0.42) {
            musicNoteAccum = 0;
            const atten = Math.max(0, 1 - p.distToMusicStage / 68);
            const note = pentatonic[musicStepIdx % pentatonic.length];
            musicStepIdx++;
            playTone(note, 0.38, 0.065 * atten, "triangle", outdoorFilter);
          }
        }
      }
    },
    getDebugState: () => ({
      unlocked,
      interiorMuffle: Number(currentMuffle.toFixed(2)),
      surfGain: Number(lastSurf.toFixed(3)),
      rainGain: Number(lastRain.toFixed(3)),
      trafficGain: Number(lastTraffic.toFixed(3)),
    }),
    dispose() {
      try {
        ctx?.close();
      } catch {
        // ignore
      }
      ctx = null;
    },
  };
}
