import * as THREE from "three";
import type { TerrainSystem } from "../../city/terrain";
import type { CitizenProfile, InteriorDef, SimLodTier } from "../core/types";
import { createArticulatedCharacter, type ArticulatedCharacterRig } from "../player/characterRig";
import type { WorldState } from "../core/worldState";
import type { GameEventBus } from "../core/eventBus";

export interface CitizenRuntime {
  profile: CitizenProfile;
  rig: ArticulatedCharacterRig | null;
  pos: THREE.Vector3;
  yaw: number;
  lod: SimLodTier;
  currentActivity: string;
  targetPos: THREE.Vector3;
  seekingShelter: boolean;
  waitTimer: number;
}

export interface NpcEcosystem {
  group: THREE.Group;
  citizens: CitizenRuntime[];
  interactWithCitizen: (id: string) => { name: string; role: string; text: string; tip: string } | null;
  getLodCounts: () => Record<SimLodTier, number>;
  getShelteringCount: () => number;
  update: (
    dtSec: number,
    playerPos: THREE.Vector3,
    hour: number,
    isRaining: boolean,
    musicActive: boolean,
    npcDensity: number
  ) => void;
  dispose: () => void;
}

const SHELTER_ANCHORS: Array<[number, number, number]> = [
  [162.0, 2.08, -458.5], // Yefeng Qilou arcade
  [180.0, 2.08, -461.5], // Residence Qilou arcade
  [162.0, 2.08, -427.5], // Qingbuliang Qilou arcade
  [56.0, 2.08, -443.2],  // Haifeng Coastal Cafe interior/arcade!
  [54.0, 2.08, -445.0],  // Haifeng Cafe inside
];

function buildCitizenRoster(): CitizenProfile[] {
  const roster: CitizenProfile[] = [];

  // 1. Five Persistent Venue Staff NPCs stationed inside/at their real venues!
  const staff: Array<{
    id: string;
    name: string;
    role: string;
    work: [number, number, number];
    home: [number, number, number];
    shirt: string;
    pants: string;
    hat: boolean;
    greeting: string;
    tip: string;
    interiorId?: InteriorDef["id"];
  }> = [
    {
      id: "npc_staff_yefeng",
      name: "林阿妹",
      role: "椰风便利店店长",
      work: [165.4, 2.08, -464.5],
      home: [176.0, 2.08, -466.0],
      shirt: "#168a68",
      pants: "#2b3842",
      hat: false,
      greeting: "欢迎光临椰风便利店！刚冰好的青椰水和早餐包都在柜台，按 E 可以直接挑选。",
      tip: "光明街早上 8 点最热闹，傍晚去三亚湾木栈道还能赶上日落吉他弹唱呢。",
      interiorId: "yefeng_convenience",
    },
    {
      id: "npc_staff_cafe",
      name: "陈海涛",
      role: "海风咖啡主理人",
      work: [59.4, 2.08, -448.6],
      home: [110.0, 2.08, -438.0],
      shirt: "#3e2d24",
      pants: "#25292e",
      hat: false,
      greeting: "海风咖啡馆随时欢迎避暑避雨！来一杯海南兴隆庄园手冲，坐窗边看椰影摇曳。",
      tip: "下雨天街上的行人和骑友都会跑来骑楼和咖啡馆躲雨，雨后滨海大道的倒影特别适合拍照！",
      interiorId: "haifeng_cafe",
    },
    {
      id: "npc_staff_qingbuliang",
      name: "吴兰阿婆",
      role: "阿婆清补凉掌勺",
      work: [158.6, 2.08, -421.2],
      home: [172.0, 2.08, -418.0],
      shirt: "#b83a2d",
      pants: "#3a3632",
      hat: false,
      greeting: "来一碗正宗老椰奶清补凉消消暑吧！店里桌椅随便坐，也能接外卖单送到海边哦。",
      tip: "老城区骑楼首层退进去三米多，就是为了海南大太阳和突然落雨时给大家遮风挡雨。",
      interiorId: "qingbuliang_eatery",
    },
    {
      id: "npc_staff_residence",
      name: "周叔",
      role: "海景公寓管家",
      work: [183.6, 2.08, -467.8],
      home: [182.0, 2.08, -466.0],
      shirt: "#39526b",
      pants: "#222933",
      hat: false,
      greeting: "回公寓啦！随时可以在前台休息睡到天亮，顺便把今天的旅行相册和进度保存好。",
      tip: "出门右转就是 8 路滨海公交站，顺着光明街往西走 200 米就能直达三亚湾沙滩。",
      interiorId: "residence_lobby",
    },
    {
      id: "npc_staff_coconut",
      name: "黎大哥",
      role: "三亚湾鲜椰摊主",
      work: [6.5, 2.06, -410.5],
      home: [70.0, 2.08, -435.0],
      shirt: "#e68a2e",
      pants: "#4c5860",
      hat: true,
      greeting: "刚从树上摘的本地金椰！现砍现喝甜得很，旁边游艇码头还能出海绕凤凰岛转一圈！",
      tip: "傍晚 6 点出头太阳落向凤凰岛后面，用 50mm 焦距拍海面倒影最出片！",
    },
  ];

  for (const s of staff) {
    roster.push({
      id: s.id,
      name: s.name,
      occupation: s.role,
      district: "光明街·三亚湾核心",
      homePos: s.home,
      workPos: s.work,
      shirtColor: s.shirt,
      pantsColor: s.pants,
      skinTone: "#dfa97e",
      hasHat: s.hat,
      umbrellaColor: "#2a8fa8",
      speedMps: 1.35,
      greetings: [s.greeting, `又见面啦！${s.greeting}`],
      localTip: s.tip,
      schedule: [
        { startHour: 0, endHour: 6.5, activity: "sleep_home", targetPos: s.home, interiorId: s.interiorId },
        { startHour: 6.5, endHour: 22.5, activity: "work_shop", targetPos: s.work, interiorId: s.interiorId },
        { startHour: 22.5, endHour: 24, activity: "sleep_home", targetPos: s.home, interiorId: s.interiorId },
      ],
    });
  }

  // 2. 33 Persistent Roving Citizens across Guangming St, Sanya Bay Coast, Park & Expansion Sectors
  const firstNames = ["陈", "林", "王", "符", "吴", "黄", "黎", "周", "张", "李", "郑"];
  const givenNames = ["海生", "椰儿", "明远", "婉清", "阿福", "晓峰", "思琪", "志强", "小芸", "文博", "美玲"];
  const occupations = [
    { role: "三亚湾游客", shirt: "#f28c6b", pants: "#ebe3d5", hat: true, speed: 1.25 },
    { role: "老城上班族", shirt: "#dce6f0", pants: "#2b3948", hat: false, speed: 1.55 },
    { role: "海滨晨练长者", shirt: "#f5f0e2", pants: "#596268", hat: true, speed: 1.05 },
    { role: "街区美食爱好者", shirt: "#e8b954", pants: "#3a454d", hat: false, speed: 1.35 },
    { role: "摄影旅拍客", shirt: "#357c74", pants: "#2c3238", hat: true, speed: 1.4 },
    { role: "骑楼商区居民", shirt: "#6c8ebf", pants: "#3b4248", hat: false, speed: 1.3 },
  ];
  const umbColors = ["#e85d4a", "#2a8fa8", "#f0b43a", "#3fa36c", "#7c63b8"];

  const streetWaypoints: Array<[number, number, number]> = [
    [195, 2.08, -455], [172, 2.08, -452], [148, 2.08, -445], [122, 2.08, -438],
    [88, 2.08, -433], [56, 2.08, -438], [32, 2.08, -424], [14, 2.06, -415],
    [-16, 1.32, -410], [-28, 1.24, -402], [-22, 1.24, -378], [-12, 1.24, -350],
    [164, 2.08, -430], [184, 2.08, -436], [218, 2.08, -450], [260, 2.08, -458],
    [340, 2.08, -470], [430, 2.08, -482], // Expansion Jiefang Rd corridor (S2-S3 citizens!)
  ];

  const tips = [
    "三亚湾的椰子树干刷白灰是为了防虫防晒，也是海南滨海大道的经典特征。",
    "按 Tab 打开「椰岛通」手机，可以随时查看 8 路公交还要几秒进站。",
    "听说周末傍晚椰梦长廊这边会摆起海边椰林市集，特别热闹。",
    "在光明街阿婆清补凉和海风咖啡馆之间走一圈，刚好感受老城和海岸的过渡。",
    "往东穿过胜利路就是解放路老城区扩张片区，可以骑车或者开车一路逛过去。",
  ];

  for (let i = 0; i < 33; i++) {
    const occ = occupations[i % occupations.length];
    const name = `${firstNames[i % firstNames.length]}${givenNames[(i * 3) % givenNames.length]}`;
    const home = streetWaypoints[i % streetWaypoints.length];
    const work = streetWaypoints[(i * 5 + 3) % streetWaypoints.length];
    const beachSpot = streetWaypoints[8 + (i % 4)];
    const shopSpot = i % 2 === 0 ? [162.0, 2.08, -456.5] as [number, number, number] : [56.0, 2.08, -440.5] as [number, number, number];

    roster.push({
      id: `npc_cit_${String(i + 1).padStart(2, "0")}`,
      name,
      occupation: occ.role,
      district: i >= 27 ? "解放路老城扩张区" : i % 3 === 0 ? "三亚湾椰梦长廊" : "光明街骑楼区",
      homePos: home,
      workPos: work,
      shirtColor: occ.shirt,
      pantsColor: occ.pants,
      skinTone: i % 2 === 0 ? "#dfb188" : "#d49e74",
      hasHat: occ.hat,
      umbrellaColor: umbColors[i % umbColors.length],
      speedMps: occ.speed + (i % 3) * 0.08,
      greetings: [
        `你好呀！我是${name}（${occ.role}），今天三亚湾的风真舒服。`,
        `又碰面啦！刚逛完光明街，你也在体验三亚的慢生活吗？`,
      ],
      localTip: tips[i % tips.length],
      schedule: [
        { startHour: 0, endHour: 6.5, activity: "sleep_home", targetPos: home },
        { startHour: 6.5, endHour: 9.5, activity: "commute", targetPos: shopSpot },
        { startHour: 9.5, endHour: 12.5, activity: "stroll_beach", targetPos: beachSpot },
        { startHour: 12.5, endHour: 15.0, activity: "shop_visit", targetPos: work },
        { startHour: 15.0, endHour: 17.5, activity: "cafe_relax", targetPos: shopSpot },
        { startHour: 17.5, endHour: 20.5, activity: "stroll_beach", targetPos: beachSpot },
        { startHour: 20.5, endHour: 24.0, activity: "sleep_home", targetPos: home },
      ],
    });
  }

  return roster;
}

export function createNpcEcosystem(
  terrain: TerrainSystem,
  state: WorldState,
  bus: GameEventBus,
  csmSetup: (m: THREE.Material) => void
): NpcEcosystem {
  const group = new THREE.Group();
  group.name = "R3_CitizenEcosystem";
  const roster = buildCitizenRoster();
  const citizens: CitizenRuntime[] = [];

  for (let i = 0; i < roster.length; i++) {
    const p = roster[i];
    const startPos = new THREE.Vector3(...p.workPos);
    citizens.push({
      profile: p,
      rig: null,
      pos: startPos,
      yaw: (i * 1.1) % (Math.PI * 2),
      lod: "S2",
      currentActivity: "idle",
      targetPos: startPos.clone(),
      seekingShelter: false,
      waitTimer: (i % 5) * 1.2,
    });
  }

  function pickCitizenArchetype(c: CitizenRuntime): {
    archetype: import("../assets/r35AssetLibrary").R35CharacterArchetype;
    hairColor: string;
  } {
    const id = c.profile.id;
    const occ = c.profile.occupation;
    if (id === "npc_staff_qingbuliang" || id === "npc_staff_coconut") {
      return { archetype: "r35_char_vendor", hairColor: id === "npc_staff_qingbuliang" ? "#5a5652" : "#1c1816" };
    }
    if (id === "npc_staff_yefeng") return { archetype: "r35_char_resident_f", hairColor: "#1d1715" };
    if (id === "npc_staff_cafe") return { archetype: "r35_char_vendor", hairColor: "#261d18" };
    if (id === "npc_staff_residence") return { archetype: "r35_char_elder", hairColor: "#6e6b66" };

    const num = parseInt(id.replace(/\D/g, ""), 10) || 0;
    if (/长者/.test(occ)) return { archetype: "r35_char_elder", hairColor: num % 2 === 0 ? "#7a7670" : "#4e4a46" };
    if (/游客|摄影/.test(occ)) return { archetype: "r35_char_tourist", hairColor: num % 3 === 0 ? "#3c281c" : "#1d1815" };
    if (/美食/.test(occ)) return { archetype: num % 2 === 0 ? "r35_char_courier" : "r35_char_vendor", hairColor: "#1c1815" };
    if (num % 2 === 0) return { archetype: "r35_char_resident_f", hairColor: num % 4 === 0 ? "#342218" : "#1b1614" };
    return { archetype: "r35_char_resident_m", hairColor: "#1c1816" };
  }

  function ensureRig(c: CitizenRuntime): ArticulatedCharacterRig {
    if (c.rig) return c.rig;
    const { archetype, hairColor } = pickCitizenArchetype(c);
    c.rig = createArticulatedCharacter(
      {
        shirtColor: c.profile.shirtColor,
        pantsColor: c.profile.pantsColor,
        skinTone: c.profile.skinTone,
        hairColor,
        hasHat: c.profile.hasHat,
        umbrellaColor: c.profile.umbrellaColor,
        archetype,
      },
      csmSetup
    );
    c.rig.root.position.copy(c.pos);
    group.add(c.rig.root);
    return c.rig;
  }

  function getNearestShelter(pos: THREE.Vector3): THREE.Vector3 {
    let best = SHELTER_ANCHORS[0];
    let bestD = Infinity;
    for (const s of SHELTER_ANCHORS) {
      const d = Math.hypot(pos.x - s[0], pos.z - s[2]);
      if (d < bestD) {
        bestD = d;
        best = s;
      }
    }
    return new THREE.Vector3(best[0] + (Math.sin(pos.x) * 1.8), best[1], best[2] + (Math.cos(pos.z) * 1.2));
  }

  const lodCounts: Record<SimLodTier, number> = { S0: 0, S1: 0, S2: 0, S3: 0 };
  let shelteringCount = 0;
  let lowFreqAccum = 0;

  return {
    group,
    citizens,
    interactWithCitizen(id: string) {
      const c = citizens.find((x) => x.profile.id === id);
      if (!c) return null;
      const meets = state.recordNpcMeet(id);
      const baseText = meets > 1 ? c.profile.greetings[1] || c.profile.greetings[0] : c.profile.greetings[0];
      const weatherNote = c.seekingShelter
        ? "（正在骑楼/咖啡馆躲避热带阵雨）"
        : c.currentActivity === "listen_music"
          ? "（正在欣赏日落海滨原声弹唱）"
          : "";
      const text = `${baseText}${weatherNote}`;
      bus.emit("npc:dialogue", {
        npcId: id,
        name: c.profile.name,
        role: c.profile.occupation,
        text,
        tip: c.profile.localTip,
      });
      return { name: c.profile.name, role: c.profile.occupation, text, tip: c.profile.localTip };
    },
    getLodCounts: () => ({ ...lodCounts }),
    getShelteringCount: () => shelteringCount,
    update(dtSec, playerPos, hour, isRaining, musicActive, npcDensity) {
      lowFreqAccum += dtSec;
      const runLowFreq = lowFreqAccum >= 0.45;
      if (runLowFreq) lowFreqAccum = 0;

      lodCounts.S0 = 0;
      lodCounts.S1 = 0;
      lodCounts.S2 = 0;
      lodCounts.S3 = 0;
      shelteringCount = 0;

      const maxActive = Math.max(12, Math.round(citizens.length * npcDensity));
      let s0Budget = 18; // Cap full articulated rigs around player for Apple M5 draw-call budget

      for (let idx = 0; idx < citizens.length; idx++) {
        const c = citizens[idx];
        const isStaff = c.profile.id.startsWith("npc_staff_");
        const enabled = isStaff || idx < maxActive;
        if (!enabled) {
          if (c.rig) c.rig.setVisible(false);
          c.lod = "S3";
          lodCounts.S3++;
          continue;
        }

        // Determine current hourly schedule slot
        const h = ((hour % 24) + 24) % 24;
        const slot =
          c.profile.schedule.find((s) => h >= s.startHour && h < s.endHour) ||
          c.profile.schedule[0];

        // Dynamic weather & Sunset Music Event overrides!
        if (!isStaff && isRaining && slot.activity !== "sleep_home") {
          if (!c.seekingShelter) {
            c.seekingShelter = true;
            c.targetPos.copy(getNearestShelter(c.pos));
          }
          c.currentActivity = "rain_shelter";
          shelteringCount++;
        } else if (!isStaff && musicActive && idx % 4 === 0) {
          c.seekingShelter = false;
          c.currentActivity = "listen_music";
          const ang = (idx * 0.7) % (Math.PI * 1.4) - 0.7;
          c.targetPos.set(-25.0 + Math.cos(ang) * 5.5, 1.24, -405.0 + Math.sin(ang) * 4.5);
        } else {
          c.seekingShelter = false;
          c.currentActivity = slot.activity;
          if (isStaff) {
            c.targetPos.set(...slot.targetPos);
          } else {
            const distToTarget = Math.hypot(c.targetPos.x - c.pos.x, c.targetPos.z - c.pos.z);
            if (distToTarget < 1.2) {
              c.waitTimer -= dtSec;
              if (c.waitTimer <= 0) {
                // Gently stroll around the scheduled district anchor!
                const jitterX = Math.sin(idx * 3.1 + hour * 2.0) * 14.0;
                const jitterZ = Math.cos(idx * 2.7 + hour * 1.7) * 9.0;
                c.targetPos.set(
                  slot.targetPos[0] + jitterX,
                  slot.targetPos[1],
                  slot.targetPos[2] + jitterZ
                );
                c.waitTimer = 3.0 + (idx % 4) * 1.5;
              }
            }
          }
        }

        // Compute 4-tier Simulation LOD (S0 / S1 / S2 / S3)
        const dist = Math.hypot(c.pos.x - playerPos.x, c.pos.z - playerPos.z);
        if ((dist < 52 || isStaff) && s0Budget > 0) {
          c.lod = "S0";
          s0Budget--;
        } else if (dist < 115) {
          c.lod = "S1";
        } else if (dist < 240) {
          c.lod = "S2";
        } else {
          c.lod = "S3";
        }
        lodCounts[c.lod]++;

        // Step movement (full rate for S0/S1, low-freq for S2/S3 so offscreen citizens STILL progress their day!)
        const shouldStep = c.lod === "S0" || c.lod === "S1" || runLowFreq;
        let moving = false;
        if (shouldStep) {
          const stepDt = c.lod === "S0" || c.lod === "S1" ? dtSec : 0.45;
          const dx = c.targetPos.x - c.pos.x;
          const dz = c.targetPos.z - c.pos.z;
          const d = Math.hypot(dx, dz);
          if (d > 0.65) {
            const spd = c.seekingShelter ? c.profile.speedMps * 1.75 : c.profile.speedMps;
            const move = Math.min(d, spd * stepDt);
            c.pos.x += (dx / d) * move;
            c.pos.z += (dz / d) * move;
            const targetYaw = Math.atan2(dx, dz);
            const deltaYaw = Math.atan2(Math.sin(targetYaw - c.yaw), Math.cos(targetYaw - c.yaw));
            c.yaw += deltaYaw * Math.min(1, stepDt * 7.5);
            moving = true;
          }
          const sdf = terrain.sampleCoastSdf(c.pos.x, c.pos.z);
          c.pos.y = sdf > 28 ? Math.max(2.08, terrain.sampleGroundHeight(c.pos.x, c.pos.z)) : Math.max(1.24, terrain.sampleGroundHeight(c.pos.x, c.pos.z));
        }

        // Visual representation governed by Simulation LOD!
        if (c.lod === "S0" || c.lod === "S1") {
          const rig = ensureRig(c);
          rig.setVisible(true);
          rig.root.position.copy(c.pos);
          rig.root.rotation.y = c.yaw;
          const animState = moving ? (c.seekingShelter ? "jog" : "walk") : "idle";
          // Close umbrella once arrived inside Qilou arcade / cafe shelter (no indoor umbrellas!)
          const distToTarget = Math.hypot(c.targetPos.x - c.pos.x, c.targetPos.z - c.pos.z);
          const underShelter = c.seekingShelter && distToTarget < 5.5;
          const holdUmb = isRaining && !isStaff && !underShelter && c.lod === "S0";
          rig.updateAnimation(dtSec, animState, moving ? 1.0 : 0.0, holdUmb);
        } else if (c.rig) {
          c.rig.setVisible(false);
        }
      }
    },
    dispose() {
      // Shared geometries remain lightweight; group cleaned by scene disposal
    },
  };
}
