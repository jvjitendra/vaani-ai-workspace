/* Vaani AI — Interactive Snowman & Seasonal Weather Effects Engine */
(function () {
  const STORAGE_KEY_ENABLED = "vaani_fx_enabled";
  const STORAGE_KEY_MODE = "vaani_fx_mode";

  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let enabled = localStorage.getItem(STORAGE_KEY_ENABLED) !== "false" && !reducedMotion;
  let selectedMode = localStorage.getItem(STORAGE_KEY_MODE) || "auto"; // auto | winter | summer | rainy | autumn
  let activeSeason = "winter";
  let windSpeed = 1.2;
  let rainIntensity = "moderate"; // light | moderate | heavy

  let canvas = null;
  let ctx = null;
  let rafId = null;
  let lastTime = 0;
  let hiddenAt = 0;
  let snowProfile = [];
  let bottomProfile = [];
  const PROFILE_BINS = 48;
  let composerSurface = null;
  let resizeObs = null;

  function updateComposerSurface() {
    const heroComp = document.querySelector(".hero-composer");
    const chatComp = document.querySelector(".chat-composer");
    const chatShell = document.getElementById("chatShell");
    const useChat = chatShell && chatShell.getAttribute("aria-hidden") === "false";
    const el = (useChat ? chatComp : heroComp) || heroComp || chatComp;
    if (!el) { composerSurface = null; return; }
    const rect = el.getBoundingClientRect();
    if (rect.width < 100 || rect.height < 20) { composerSurface = null; return; }
    composerSurface = { left: rect.left + 12, right: rect.right - 12, top: rect.top, width: rect.width - 24 };
    if (resizeObs) {
      resizeObs.disconnect();
      resizeObs.observe(el);
    }
  }

  function resetSnowProfile() {
    snowProfile = new Array(PROFILE_BINS).fill(1);
    bottomProfile = new Array(PROFILE_BINS).fill(3);
  }
  let mouse = { x: window.innerWidth / 2, y: window.innerHeight / 2 };

  // Entities
  let particles = [];
  let meltParticles = [];
  let snowballs = [];
  let snowmen = [];
  let activeRollBall = null;
  let dragBall = null;
  let dragSnowman = null;
  let dragOffset = { x: 0, y: 0 };
  let frostRings = [];
  let nextSnowmanId = 1;
  const MAX_SNOWMEN = 3;
  const MAX_SNOWBALLS = 4;
  const PROXIMITY_RADIUS = 48;

  function toCanvasCoords(clientX, clientY) {
    if (!canvas) return { x: clientX, y: clientY };
    const rect = canvas.getBoundingClientRect();
    return {
      x: (clientX - rect.left) * (canvas.width / Math.max(1, rect.width)),
      y: (clientY - rect.top) * (canvas.height / Math.max(1, rect.height)),
    };
  }

  function detectCalendarSeason(lat, monthIdx) {
    const m = typeof monthIdx === "number" ? monthIdx : new Date().getMonth();
    const hasLat = typeof lat === "number" && !Number.isNaN(lat);
    const isSouthern = hasLat && lat < 0;
    const isTropical = hasLat && Math.abs(lat) < 23.5;

    if (isTropical) {
      // Wet vs dry seasonal pattern by hemisphere
      if (!isSouthern) return (m >= 5 && m <= 9) ? "rainy" : "summer";
      return (m >= 11 || m <= 3) ? "rainy" : "summer";
    }

    if (isSouthern) {
      if (m === 11 || m <= 1) return "summer";
      if (m >= 2 && m <= 4) return "autumn";
      if (m >= 5 && m <= 7) return "winter";
      return "spring";
    }

    // Northern Hemisphere temperate
    if (m === 11 || m <= 1) return "winter";
    if (m >= 2 && m <= 4) return "spring";
    if (m >= 5 && m <= 7) return "summer";
    return "autumn";
  }

  function resolveEffect(w, modeOverride, monthIdx) {
    const mode = modeOverride || selectedMode;
    if (mode && mode !== "auto") return mode;
    if (!w) return "neutral";

    const code = Number(w.weathercode ?? w.weather_code ?? -1);
    const temp = typeof w.temperature === "number" ? w.temperature : null;
    const precip = typeof w.precipitation === "number" ? w.precipitation : 0;
    const lat = typeof w.latitude === "number" ? w.latitude : null;

    if ([71, 73, 75, 77, 85, 86].includes(code) || (temp !== null && temp <= 6)) {
      return "winter";
    }
    if ([51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99].includes(code) || precip > 0.2) {
      return "rainy";
    }
    if (temp !== null && temp >= 28) {
      return "summer";
    }
    if ([2, 3, 45, 48].includes(code)) {
      return "cloudy";
    }
    return detectCalendarSeason(lat, monthIdx);
  }

  function applyWeatherData(w) {
    if (w && typeof w === "object") {
      try {
        localStorage.setItem("vaani_last_weather_cache", JSON.stringify({ ts: Date.now(), data: w }));
      } catch (_) {}
    } else if (!w) {
      try {
        const cached = JSON.parse(localStorage.getItem("vaani_last_weather_cache") || "null");
        if (cached && cached.data && (Date.now() - cached.ts) < 3600000) {
          w = cached.data;
        }
      } catch (_) {}
    }

    if (w && typeof w.windspeed === "number") {
      windSpeed = Math.max(-3.5, Math.min(3.5, (w.windspeed - 8) * 0.12));
    }
    if (w) {
      const code = Number(w.weathercode ?? w.weather_code ?? -1);
      rainIntensity = [65, 82, 95, 96, 99].includes(code) ? "heavy" : [63, 81].includes(code) ? "moderate" : "light";
    }
    activeSeason = resolveEffect(w, selectedMode);
  }

  function initEntities() {
    particles = [];
    snowballs = [];
    snowmen = [];
    const w = window.innerWidth;
    const h = window.innerHeight;

    if (activeSeason === "winter") {
      const count = Math.min(110, Math.floor(w / 14));
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 0.7 + Math.random() * 1.1,
          vy: 0.5 + Math.random() * 1.0,
          vx: (Math.random() - 0.5) * 0.45,
          layer: 0.4 + Math.random() * 0.7,
        });
      }
      // Seed no pre-popped snowballs; snow accumulates thin layer-by-layer on composer top
    } else if (activeSeason === "rainy") {
      const count = rainIntensity === "heavy" ? 160 : rainIntensity === "light" ? 65 : 110;
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          len: 10 + Math.random() * 14,
          vy: 9 + Math.random() * 6,
          vx: windSpeed * 1.4,
        });
      }
    } else if (activeSeason === "summer") {
      for (let i = 0; i < 45; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1 + Math.random() * 2.2,
          vx: (Math.random() - 0.5) * 0.4,
          vy: -0.15 - Math.random() * 0.3,
          alpha: 0.25 + Math.random() * 0.45,
        });
      }
    } else if (activeSeason === "autumn") {
      const colors = ["#f97316", "#ea580c", "#eab308", "#dc2626", "#d97706"];
      for (let i = 0; i < 36; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          size: 6 + Math.random() * 6,
          vy: 0.9 + Math.random() * 1.2,
          vx: 0.4 + Math.random() * 0.8,
          rot: Math.random() * Math.PI * 2,
          vrot: (Math.random() - 0.5) * 0.05,
          color: colors[i % colors.length],
        });
      }
    } else if (activeSeason === "spring") {
      const petals = ["#f9a8d4", "#fbcfe8", "#f472b6", "#fde68a"];
      for (let i = 0; i < 32; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          size: 4 + Math.random() * 4,
          vy: 0.5 + Math.random() * 0.8,
          vx: 0.3 + Math.random() * 0.6,
          rot: Math.random() * Math.PI * 2,
          vrot: (Math.random() - 0.5) * 0.04,
          color: petals[i % petals.length],
        });
      }
    } else if (activeSeason === "cloudy") {
      for (let i = 0; i < 18; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h * 0.55,
          r: 45 + Math.random() * 70,
          vx: 0.15 + Math.random() * 0.25,
          alpha: 0.03 + Math.random() * 0.04,
        });
      }
    }
  }

  function spawnMeltBurst(x, y, count) {
    for (let i = 0; i < (count || 8); i++) {
      if (meltParticles.length >= 48) meltParticles.shift();
      meltParticles.push({
        x,
        y,
        vx: (Math.random() - 0.5) * 3.6,
        vy: -1.0 - Math.random() * 2.2,
        r: 2 + Math.random() * 2.5,
        alpha: 0.95,
      });
    }
  }

  function spawnSnowball(x, y, r) {
    if (snowballs.length > 18) snowballs.shift();
    snowballs.push({
      x,
      y,
      vx: (Math.random() - 0.5) * 1.2,
      vy: 0,
      r: r || (12 + Math.random() * 10),
      settled: false,
    });
  }

  const HIGH_DROP_MIN_HEIGHT = 140;
  const HIGH_IMPACT_MIN_VY = 7.5;

  function createSnowmanAt(x, baseR, headR) {
    // Age oldest snowman if at capacity
    const active = snowmen.filter((s) => s.state === "HAPPY" || s.state === "DANCING");
    if (active.length >= MAX_SNOWMEN) {
      active[0].state = "AGING";
    }
    const groundY = composerSurface ? composerSurface.top : window.innerHeight;
    const r = Math.max(8, Math.min(28, baseR || 18));
    const hr = Math.max(7, Math.min(26, headR || Math.round(r * 0.72)));
    snowmen.push({
      id: nextSnowmanId++,
      x,
      baseY: groundY,
      balls: 2,
      baseR: r,
      midR: 0,
      headR: hr,
      state: "HAPPY", // HAPPY | AGING | CRACKING | MELTING | DRAGGING | FALLING
      meltProgress: 1.0,
      vy: 0,
      dragStartY: null,
      minDragY: null,
      releaseY: null,
      fallDistance: 0,
      jumpY: 0,
      jumpVy: 0,
      jumpCooldown: 0,
      headTilt: 0,
      bodyTilt: 0,
      blinkTimer: 2 + Math.random() * 4,
      blinkPhase: 0,
      doubleBlink: false,
      idlePhase: Math.random() * Math.PI * 2,
      danceSpeed: 0.04 + Math.random() * 0.025,
      personality: (Math.random() - 0.5) * 0.3,
    });
  }

  function tryFormSnowmen() {
    if (snowmen.length >= MAX_SNOWMEN + 1) return;
    // 1) Upgrade a 2-ball snowman to 3-ball snowman preserving exact 3rd ball radius
    for (const sm of snowmen) {
      if (sm.balls === 3 || sm.state === "MELTING" || sm.state === "DRAGGING") continue;
      const topY = sm.baseY - sm.baseR * 2 - sm.headR;
      const third = snowballs.find(
        (b) => b !== dragBall && Math.abs(b.x - sm.x) < sm.headR + b.r + 8 && b.y < topY + 10
      );
      if (third) {
        // Check stability: oversized ball on a tiny head slips off naturally
        if (third.r > sm.headR * 1.4) {
          third.vx = third.x >= sm.x ? 2.0 : -2.0;
          third.vy = -1.4;
          third.settled = false;
          continue;
        }
        snowballs = snowballs.filter((b) => b !== third);
        sm.balls = 3;
        sm.midR = sm.headR;
        sm.headR = third.r;
        return;
      }
    }
    // 2) Form a 2-ball snowman preserving exact ball sizes; unstable top-heavy stacks slip off
    if (snowballs.length < 2) return;
    for (let i = 0; i < snowballs.length; i++) {
      const b1 = snowballs[i];
      if (b1 === dragBall) continue;
      const b2 = snowballs.find((b, idx) => idx !== i && b !== dragBall && Math.abs(b.x - b1.x) < 32 && Math.abs(b.y - b1.y) < b1.r + b.r + 14);
      if (b2) {
        // Lower ball = larger Y (closer to ground)
        const bottom = b1.y >= b2.y ? b1 : b2;
        const top = bottom === b1 ? b2 : b1;
        if (top.r > bottom.r * 1.35) {
          top.vx = top.x >= bottom.x ? 2.1 : -2.1;
          top.vy = -1.5;
          top.settled = false;
          continue;
        }
        snowballs = snowballs.filter((b) => b !== bottom && b !== top);
        createSnowmanAt(bottom.x, bottom.r, top.r);
        break;
      }
    }
  }

  function collapseSnowman(sm, impactVx) {
    const idx = snowmen.indexOf(sm);
    if (idx !== -1) snowmen.splice(idx, 1);
    const dir = impactVx >= 0 ? 1 : -1;
    // Separate into 3 individual balls that fall, bounce, and roll
    snowballs.push(
      { x: sm.x, y: sm.baseY - sm.baseR, vx: dir * 1.8, vy: -2.5, r: sm.baseR, settled: false },
      { x: sm.x + dir * 6, y: sm.baseY - sm.baseR * 2 - sm.midR, vx: dir * 3.2, vy: -4.2, r: sm.midR, settled: false },
      { x: sm.x - dir * 4, y: sm.baseY - sm.baseR * 2 - sm.midR * 2 - sm.headR, vx: -dir * 2.6, vy: -5.4, r: sm.headR, settled: false }
    );
  }

  function updateWinter(dt) {
    const w = window.innerWidth;
    const h = window.innerHeight;
    updateComposerSurface();
    if (snowProfile.length !== PROFILE_BINS) resetSnowProfile();

    // Snowfall (passes below composer, never accumulates at bottom of viewport)
    for (const p of particles) {
      p.y += p.vy * p.layer * dt * 60;
      p.x += (p.vx + windSpeed * 0.35) * p.layer * dt * 60;
      if (composerSurface && p.x >= composerSurface.left && p.x <= composerSurface.right && Math.abs(p.y - composerSurface.top) < 6) {
        const bin = Math.min(PROFILE_BINS - 1, Math.max(0, Math.floor(((p.x - composerSurface.left) / composerSurface.width) * PROFILE_BINS)));
        snowProfile[bin] = Math.min(26, snowProfile[bin] + 0.35);
        p.y = -4;
        p.x = Math.random() * w;
      } else if (p.y > h - 6) {
        const bBin = Math.min(PROFILE_BINS - 1, Math.max(0, Math.floor((p.x / w) * PROFILE_BINS)));
        bottomProfile[bBin] = Math.min(18, (bottomProfile[bBin] || 3) + 0.2);
        p.y = -4;
        p.x = Math.random() * w;
      }
      if (p.x > w + 5) p.x = -5;
      if (p.x < -5) p.x = w + 5;
    }

    // Subtle Bottom-of-Viewport Snowbank
    if (bottomProfile.length === PROFILE_BINS) {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const bStep = w / (PROFILE_BINS - 1);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(0, h);
      for (let i = 0; i < PROFILE_BINS; i++) {
        ctx.lineTo(i * bStep, h - (bottomProfile[i] || 3));
      }
      ctx.lineTo(w, h);
      ctx.closePath();
      ctx.fillStyle = "rgba(241, 245, 249, 0.85)";
      ctx.fill();
      ctx.restore();
    }

    if (!composerSurface) return;
    const groundY = composerSurface.top;

    // Cursor-controlled snowball rolling (proximity-aware, spawns at exact cursor X if none nearby)
    if (mouse.x >= composerSurface.left && mouse.x <= composerSurface.right && Math.abs(mouse.y - groundY) < 40) {
      const bin = Math.min(PROFILE_BINS - 1, Math.max(0, Math.floor(((mouse.x - composerSurface.left) / composerSurface.width) * PROFILE_BINS)));
      const speed = Math.abs(mouse.vx || 0);
      if (speed > 0.6) {
        if (snowProfile[bin] > 1.5) {
          snowProfile[bin] = Math.max(1, snowProfile[bin] - 0.8);
        }
        const nearBall = snowballs.find((b) => b !== dragBall && Math.hypot(b.x - mouse.x, b.y - (groundY - b.r)) <= PROXIMITY_RADIUS);
        if (nearBall) {
          activeRollBall = nearBall;
        } else if (snowballs.length < MAX_SNOWBALLS) {
          spawnSnowball(mouse.x, groundY - 7, 7);
          activeRollBall = snowballs[snowballs.length - 1];
        }
        if (activeRollBall && activeRollBall !== dragBall && Math.hypot(activeRollBall.x - mouse.x, activeRollBall.y - (groundY - activeRollBall.r)) <= PROXIMITY_RADIUS * 1.6) {
          activeRollBall.vx += ((mouse.vx * 0.28) - activeRollBall.vx) * 0.25;
          activeRollBall.r = Math.min(22, activeRollBall.r + Math.min(0.25, speed * 0.03));
          activeRollBall.y = groundY - activeRollBall.r;
          activeRollBall.settled = false;
        }
      }
    }

    // Snowball physics: roll on composer top, fall freely over left/right edges to bottom snowbank
    for (const b of snowballs) {
      if (b === dragBall) continue;
      b.vy += 0.28 * dt * 60;
      b.x += b.vx * dt * 60;
      b.y += b.vy * dt * 60;
      b.rot = (b.rot || 0) + (b.vx / Math.max(8, b.r)) * dt * 60;

      const onComposerX = b.x >= composerSurface.left && b.x <= composerSurface.right;
      if (onComposerX && b.y + b.r >= groundY && b.y - b.r < groundY + 14 && b.vy >= 0) {
        if (b.vy > 4.2) {
          spawnMeltBurst(b.x, groundY - 2, 8);
          snowballs.splice(snowballs.indexOf(b), 1);
          continue;
        }
        b.y = groundY - b.r;
        b.vy = 0;
        b.vx *= 0.88;
        if (Math.abs(b.vx) < 0.08) {
          b.vx = 0;
          b.settled = true;
        }
      } else if (b.y + b.r >= h - 4) {
        if (b.vy > 4.2) {
          spawnMeltBurst(b.x, h - 4, 9);
          snowballs.splice(snowballs.indexOf(b), 1);
          continue;
        }
        b.y = h - 4 - b.r;
        b.vy = 0;
        b.vx *= 0.82;
        if (Math.abs(b.vx) < 0.08) {
          b.vx = 0;
          b.settled = true;
        }
      }
      if (b.x - b.r < 0) { b.x = b.r; b.vx = Math.abs(b.vx) * 0.5; }
      if (b.x + b.r > w) { b.x = w - b.r; b.vx = -Math.abs(b.vx) * 0.5; }
    }

    // Snowball-to-snowball collisions
    for (let i = 0; i < snowballs.length; i++) {
      for (let j = i + 1; j < snowballs.length; j++) {
        const a = snowballs[i], b = snowballs[j];
        const dx = b.x - a.x, dy = b.y - a.y;
        const dist = Math.hypot(dx, dy);
        const minDist = a.r + b.r;
        if (dist > 0 && dist < minDist) {
          const nx = dx / dist, ny = dy / dist;
          const overlap = (minDist - dist) * 0.5;
          a.x -= nx * overlap; a.y -= ny * overlap;
          b.x += nx * overlap; b.y += ny * overlap;
          const dvx = a.vx - b.vx, dvy = a.vy - b.vy;
          const dot = dvx * nx + dvy * ny;
          if (dot > 0) {
            a.vx -= dot * nx * 0.7; a.vy -= dot * ny * 0.7;
            b.vx += dot * nx * 0.7; b.vy += dot * ny * 0.7;
            a.settled = false; b.settled = false;
          }
        }
      }
    }

    // Fourth-ball collision with assembled snowmen
    for (const b of [...snowballs]) {
      if (b === dragBall) continue;
      for (const sm of [...snowmen]) {
        const headY = sm.baseY - sm.baseR * 2 - sm.midR * 2 - sm.headR;
        const midY = sm.baseY - sm.baseR * 2 - sm.midR;
        const hitBody = Math.hypot(b.x - sm.x, b.y - (sm.baseY - sm.baseR)) < b.r + sm.baseR;
        const hitMid = Math.hypot(b.x - sm.x, b.y - midY) < b.r + sm.midR;
        const hitHead = Math.hypot(b.x - sm.x, b.y - headY) < b.r + sm.headR;
        const impactSpeed = Math.hypot(b.vx, b.vy);
        if ((hitBody || hitMid || hitHead) && impactSpeed >= 4.5) {
          collapseSnowman(sm, b.vx || (b.x < sm.x ? 2 : -2));
          break;
        }
      }
    }

    tryFormSnowmen();

    // Update Snowmen lifecycle: HAPPY -> AGING -> CRACKING -> MELTING -> DISAPPEARING & FALLING/IMPACT
    for (let i = snowmen.length - 1; i >= 0; i--) {
      const sm = snowmen[i];
      if (sm.state === "FALLING") {
        sm.vy += 0.48 * dt * 60;
        sm.baseY += sm.vy * dt * 60;
        const onComp = composerSurface && sm.x >= composerSurface.left && sm.x <= composerSurface.right;
        const bottomY = window.innerHeight - 8;
        const peakY = sm.minDragY !== null ? Math.min(sm.minDragY, sm.releaseY ?? sm.baseY) : (sm.releaseY ?? sm.baseY);
        const fallDist = sm.baseY - peakY;
        sm.fallDistance = fallDist;
        const isHighImpact = fallDist >= HIGH_DROP_MIN_HEIGHT && sm.vy >= HIGH_IMPACT_MIN_VY;

        if (onComp && sm.baseY >= groundY && sm.baseY <= groundY + 26) {
          sm.baseY = groundY;
          sm.vy = 0;
          if (isHighImpact) {
            spawnMeltBurst(sm.x, groundY - 6, 18);
            frostRings.push({ x: sm.x, y: groundY - 4, r: 10, maxR: 85, alpha: 0.85 });
            sm.state = "CRACKING";
            sm.meltProgress = 0.65;
          } else {
            sm.state = "HAPPY";
          }
        } else if (sm.baseY >= bottomY) {
          sm.baseY = bottomY;
          sm.vy = 0;
          if (isHighImpact) {
            spawnMeltBurst(sm.x, bottomY - 6, 18);
            frostRings.push({ x: sm.x, y: bottomY - 4, r: 10, maxR: 85, alpha: 0.85 });
            sm.state = "CRACKING";
            sm.meltProgress = 0.65;
          } else {
            sm.state = "HAPPY";
          }
        }
      } else if (sm.state === "AGING" || sm.state === "CRACKING" || sm.state === "MELTING") {
        sm.meltProgress -= 0.0055 * dt * 60;
        if (sm.meltProgress <= 0.75 && sm.meltProgress > 0.45) {
          sm.state = "CRACKING";
          if (Math.random() < 0.08) spawnMeltBurst(sm.x + (Math.random() - 0.5) * sm.baseR, sm.baseY - sm.baseR, 1);
        } else if (sm.meltProgress <= 0.45) {
          sm.state = "MELTING";
          if (Math.random() < 0.14) spawnMeltBurst(sm.x + (Math.random() - 0.5) * sm.baseR, sm.baseY - 4, 2);
        }
        if (sm.meltProgress <= 0) {
          snowmen.splice(i, 1);
          continue;
        }
      } else if (sm.state !== "DRAGGING") {
        sm.baseY = groundY;
        // Foot-level cursor interaction: displace snow beneath feet & trigger tiny natural hop
        if (sm.jumpCooldown > 0) sm.jumpCooldown -= dt;
        if (composerSurface && sm.jumpY === 0 && sm.jumpCooldown <= 0 && Math.hypot(mouse.x - sm.x, mouse.y - sm.baseY) < 28 && Math.abs(mouse.vx || 0) > 0.5) {
          const bin = Math.min(PROFILE_BINS - 1, Math.max(0, Math.floor(((sm.x - composerSurface.left) / composerSurface.width) * PROFILE_BINS)));
          snowProfile[bin] = Math.max(0, snowProfile[bin] - 1.5);
          sm.jumpVy = -3.8;
          sm.jumpCooldown = 0.7;
        }
        if (sm.jumpY < 0 || sm.jumpVy < 0) {
          sm.jumpVy += 0.35 * dt * 60;
          sm.jumpY += sm.jumpVy * dt * 60;
          if (sm.jumpY >= 0) {
            sm.jumpY = 0;
            sm.jumpVy = 0;
          }
        }
      }
    }

    // Update frost impact rings
    for (let i = frostRings.length - 1; i >= 0; i--) {
      const fr = frostRings[i];
      fr.r += 2.6 * dt * 60;
      fr.alpha -= 0.025 * dt * 60;
      if (fr.alpha <= 0 || fr.r >= fr.maxR) frostRings.splice(i, 1);
    }

    // Decay mouse.vx so a stationary cursor does not keep pushing a settled snowball
    mouse.vx = (mouse.vx || 0) * 0.75;

    // Update scattering & melting snow fragments
    for (let i = meltParticles.length - 1; i >= 0; i--) {
      const m = meltParticles[i];
      m.vy += 0.18 * dt * 60;
      m.x += m.vx * dt * 60;
      m.y += m.vy * dt * 60;
      m.r *= 0.965;
      m.alpha -= 0.02 * dt * 60;
      if (m.alpha <= 0 || m.r < 0.4) meltParticles.splice(i, 1);
    }
  }

  function drawWinter() {
    // Snowflakes
    ctx.fillStyle = "rgba(255, 255, 255, 0.78)";
    for (const p of particles) {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Melting fragment particles
    for (const m of meltParticles) {
      ctx.fillStyle = `rgba(248, 250, 252, ${Math.max(0, m.alpha)})`;
      ctx.beginPath();
      ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Subtle Bottom-of-Viewport Snowbank
    if (bottomProfile.length === PROFILE_BINS) {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const bStep = w / (PROFILE_BINS - 1);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(0, h);
      for (let i = 0; i < PROFILE_BINS; i++) {
        ctx.lineTo(i * bStep, h - (bottomProfile[i] || 3));
      }
      ctx.lineTo(w, h);
      ctx.closePath();
      ctx.fillStyle = "rgba(241, 245, 249, 0.85)";
      ctx.fill();
      ctx.restore();
    }

    if (!composerSurface) return;
    const groundY = composerSurface.top;

    // 3D Sculpted Snow Cap on TOP of the Chat Composer
    if (snowProfile.length === PROFILE_BINS) {
      const step = composerSurface.width / (PROFILE_BINS - 1);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(composerSurface.left, groundY + 4);
      for (let i = 0; i < PROFILE_BINS; i++) {
        const px = composerSurface.left + i * step;
        const py = groundY - snowProfile[i];
        if (i === 0) ctx.lineTo(px, py);
        else {
          const prevX = composerSurface.left + (i - 1) * step;
          const prevY = groundY - snowProfile[i - 1];
          ctx.quadraticCurveTo(prevX, prevY, (prevX + px) / 2, (prevY + py) / 2);
        }
      }
      ctx.lineTo(composerSurface.right, groundY + 4);
      ctx.closePath();
      const capGrad = ctx.createLinearGradient(0, groundY - 26, 0, groundY + 4);
      capGrad.addColorStop(0, "rgba(255, 255, 255, 0.96)");
      capGrad.addColorStop(0.6, "rgba(226, 232, 240, 0.92)");
      capGrad.addColorStop(1, "rgba(148, 163, 184, 0.85)");
      ctx.fillStyle = capGrad;
      ctx.shadowColor = "rgba(0, 0, 0, 0.35)";
      ctx.shadowBlur = 8;
      ctx.shadowOffsetY = 3;
      ctx.fill();
      ctx.restore();
    }

    // Snowballs
    for (const b of snowballs) {
      const grad = ctx.createRadialGradient(b.x - b.r * 0.3, b.y - b.r * 0.3, b.r * 0.1, b.x, b.y, b.r);
      grad.addColorStop(0, "#ffffff");
      grad.addColorStop(1, "#cbd5e1");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Frost impact shockwave rings
    for (const fr of frostRings) {
      ctx.save();
      ctx.strokeStyle = `rgba(224, 242, 254, ${Math.max(0, fr.alpha)})`;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(fr.x, fr.y, fr.r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Assembled Snowmen: grounded natural body (no bamboo-stick wobble), foot hop, & true physical melt/slush
    for (const sm of snowmen) {
      const mp = Math.max(0, sm.meltProgress);
      const isMelting = sm.state === "CRACKING" || sm.state === "MELTING";
      const meltScaleY = isMelting ? Math.max(0.22, 0.22 + 0.78 * mp) : 1;
      const meltScaleX = isMelting ? (1 + (1 - mp) * 0.42) : 1;
      const meltAlpha = mp < 0.15 ? Math.max(0.1, mp / 0.15) : 1;

      // Visible Frost White slush puddle when melting
      if (isMelting) {
        ctx.save();
        ctx.globalAlpha = Math.min(0.9, mp * 2.5);
        ctx.fillStyle = "#f1f5f9";
        ctx.beginPath();
        ctx.ellipse(sm.x, sm.baseY - 2, sm.baseR * (1.1 + (1 - mp) * 0.85), 3 + mp * 4, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      ctx.save();
      ctx.globalAlpha = meltAlpha;
      ctx.translate(sm.x, sm.baseY + (sm.jumpY || 0));
      ctx.scale(meltScaleX, meltScaleY);
      ctx.translate(-sm.x, -sm.baseY);
      const bodyY = sm.baseY - sm.baseR;
      const midY = sm.baseY - sm.baseR * 2 - sm.midR + 4;
      // Upper body + twig arms (only if 3-ball snowman; 2-ball snowman has arms on lower body)
      const isThree = sm.balls === 3;
      const headY = isThree ? (midY - sm.midR - sm.headR + 3) : (bodyY - sm.baseR - sm.headR + 3);

      // Coordinated full-body cursor tracking (disabled during drag/melt/fall)
      const trackActive = sm.state === "HAPPY" || sm.state === "AGING";
      const dx = mouse.x - sm.x;
      const dy = mouse.y - headY;
      const targetLookX = trackActive ? Math.max(-1, Math.min(1, dx / 220)) : 0;
      const targetLookY = trackActive ? Math.max(-1, Math.min(1, dy / 180)) : 0;
      sm.lookX = (sm.lookX || 0) + (targetLookX - (sm.lookX || 0)) * 0.1;
      sm.lookY = (sm.lookY || 0) + (targetLookY - (sm.lookY || 0)) * 0.1;
      sm.bodyTilt = 0; // Grounded stable torso — no bamboo-stick wobble
      sm.headTilt += (sm.lookX * 0.09 - (sm.headTilt || 0)) * 0.1;
      const rootShiftX = 0;

      // Natural blinking with occasional double-blink
      sm.blinkTimer -= 0.016;
      if (sm.blinkTimer <= 0 && sm.blinkPhase === 0) {
        sm.blinkPhase = 1;
        sm.doubleBlink = Math.random() < 0.25;
      }
      let eyeScaleY = 1;
      if (sm.blinkPhase > 0) {
        sm.blinkPhase += 0.22;
        eyeScaleY = Math.max(0.08, Math.abs(Math.cos(sm.blinkPhase * Math.PI * 0.5)));
        if (sm.blinkPhase >= 2) {
          if (sm.doubleBlink) {
            sm.doubleBlink = false;
            sm.blinkPhase = 0.2;
          } else {
            sm.blinkPhase = 0;
            sm.blinkTimer = 3 + Math.random() * 4;
          }
        }
      }

      // Two small feet/legs emerging from lower body
      for (const lx of [-sm.baseR * 0.48, sm.baseR * 0.48]) {
        ctx.fillStyle = "#e2e8f0";
        ctx.beginPath();
        ctx.ellipse(sm.x + lx, sm.baseY - 2, 6, 3.5, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // Lower body (with subtle balance shift)
      const bGrad = ctx.createRadialGradient(sm.x + rootShiftX - sm.baseR * 0.3, bodyY - sm.baseR * 0.3, sm.baseR * 0.1, sm.x + rootShiftX, bodyY, sm.baseR);
      bGrad.addColorStop(0, "#ffffff");
      bGrad.addColorStop(1, "#cbd5e1");
      ctx.fillStyle = bGrad;
      ctx.beginPath();
      ctx.arc(sm.x + rootShiftX, bodyY, sm.baseR, 0, Math.PI * 2);
      ctx.fill();

      // Upper body + twig arms (inherits bodyTilt)
      ctx.save();
      ctx.translate(sm.x + rootShiftX, bodyY);
      ctx.rotate(sm.bodyTilt);
      const midOffY = midY - bodyY;
      const sway = Math.sin(sm.idlePhase) * 2.5;

      if (isThree) {
        const mGrad = ctx.createRadialGradient(-sm.midR * 0.3, midOffY - sm.midR * 0.3, sm.midR * 0.1, 0, midOffY, sm.midR);
        mGrad.addColorStop(0, "#ffffff");
        mGrad.addColorStop(1, "#cbd5e1");
        ctx.fillStyle = mGrad;
        ctx.beginPath();
        ctx.arc(0, midOffY, sm.midR, 0, Math.PI * 2);
        ctx.fill();

        // Orange scarf on 3-ball snowman
        ctx.fillStyle = "#ea580c";
        ctx.fillRect(-sm.midR * 0.75, midOffY - sm.midR + 1, sm.midR * 1.5, 5);
        ctx.fillRect(sm.midR * 0.25, midOffY - sm.midR + 4, 5, 11);
      }

      const armY = isThree ? midOffY : 0;
      const armR = isThree ? sm.midR : sm.baseR;
      ctx.strokeStyle = "#475569";
      ctx.lineWidth = 2;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-armR + 2, armY);
      ctx.lineTo(-armR - 11, armY - 7 + sway);
      ctx.moveTo(armR - 2, armY);
      ctx.lineTo(armR + 11, armY - 7 - sway);
      ctx.stroke();

      // No stomach buttons — clean snow torso

      // Head (tracks cursor) — ONLY the topmost head has a face
      const headOffY = headY - bodyY;
      ctx.save();
      ctx.translate(0, headOffY);
      ctx.rotate(sm.headTilt);

      const hGrad = ctx.createRadialGradient(-sm.headR * 0.3, -sm.headR * 0.3, sm.headR * 0.1, 0, 0, sm.headR);
      hGrad.addColorStop(0, "#ffffff");
      hGrad.addColorStop(1, "#cbd5e1");
      ctx.fillStyle = hGrad;
      ctx.beginPath();
      ctx.arc(0, 0, sm.headR, 0, Math.PI * 2);
      ctx.fill();

      // Face group scaled proportionally to actual headR (tiny, small, medium, large, XL)
      const fScale = Math.max(0.65, Math.min(1.65, sm.headR / 13));
      const faceX = (sm.lookX || 0) * 3.8 * fScale;
      const faceY = (sm.lookY || 0) * 2.2 * fScale;
      const pupilDx = (sm.lookX || 0) * 1.4 * fScale;
      const pupilDy = (sm.lookY || 0) * 1.2 * fScale;
      for (const ex of [-4.5 * fScale, 4.5 * fScale]) {
        ctx.save();
        ctx.translate(faceX + ex, faceY - 3 * fScale);
        ctx.scale(1, eyeScaleY);
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(0, 0, 2.8 * fScale, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#0f172a";
        ctx.beginPath();
        ctx.arc(pupilDx, pupilDy, 1.5 * fScale, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // Attached carrot nose scaled proportionally to headR
      const noseLen = (4 + Math.abs(sm.lookX || 0) * 6) * fScale;
      const noseDir = (sm.lookX || 0) >= -0.05 ? 1 : -1;
      ctx.fillStyle = "#ea580c";
      ctx.beginPath();
      ctx.moveTo(faceX, faceY - 0.5 * fScale);
      ctx.quadraticCurveTo(faceX + noseDir * noseLen, faceY + 1.0 * fScale, faceX + noseDir * noseLen, faceY + 2.0 * fScale);
      ctx.quadraticCurveTo(faceX + noseDir * (noseLen * 0.5), faceY + 3.2 * fScale, faceX, faceY + 3.0 * fScale);
      ctx.closePath();
      ctx.fill();

      ctx.restore();
      ctx.restore();

      // Visible cracks during CRACKING / MELTING states
      if (sm.state === "CRACKING" || sm.state === "MELTING") {
        ctx.strokeStyle = "rgba(100, 116, 139, 0.55)";
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(sm.x - 5, bodyY - 4);
        ctx.lineTo(sm.x + 2, bodyY + 3);
        ctx.lineTo(sm.x - 3, bodyY + 9);
        ctx.stroke();
      }
      ctx.restore();
    }
  }

  function updateAndDrawOtherSeasons(dt) {
    const w = window.innerWidth;
    const h = window.innerHeight;

    if (activeSeason === "rainy") {
      ctx.strokeStyle = "rgba(147, 197, 253, 0.38)";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      for (const p of particles) {
        p.y += p.vy * dt * 60;
        p.x += p.vx * dt * 60;
        if (p.y > h) { p.y = -20; p.x = Math.random() * w; }
        if (p.x > w) p.x = 0;
        if (p.x < 0) p.x = w;
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(p.x + p.vx * 1.5, p.y + p.len);
      }
      ctx.stroke();
    } else if (activeSeason === "summer") {
      const sun = ctx.createRadialGradient(w * 0.85, 40, 10, w * 0.85, 40, w * 0.45);
      sun.addColorStop(0, "rgba(251, 191, 36, 0.10)");
      sun.addColorStop(1, "rgba(251, 191, 36, 0)");
      ctx.fillStyle = sun;
      ctx.fillRect(0, 0, w, h);

      for (const p of particles) {
        p.x += p.vx * dt * 60;
        p.y += p.vy * dt * 60;
        if (p.y < -5) { p.y = h + 5; p.x = Math.random() * w; }
        ctx.fillStyle = `rgba(253, 224, 71, ${p.alpha})`;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (activeSeason === "spring") {
      for (const p of particles) {
        p.y += p.vy * dt * 60;
        p.x += (p.vx + windSpeed * 0.35) * dt * 60;
        p.rot += p.vrot * dt * 60;
        if (p.y > h + 12) { p.y = -12; p.x = Math.random() * w; }
        if (p.x > w + 12) p.x = -12;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        // Notched Korean Sakura petal silhouette
        ctx.beginPath();
        ctx.moveTo(0, -p.size);
        ctx.bezierCurveTo(p.size * 0.8, -p.size * 0.8, p.size * 0.9, p.size * 0.4, 0, p.size);
        ctx.bezierCurveTo(-p.size * 0.9, p.size * 0.4, -p.size * 0.8, -p.size * 0.8, 0, -p.size);
        ctx.fill();
        ctx.restore();
      }
    } else if (activeSeason === "autumn") {
      for (const p of particles) {
        p.y += p.vy * dt * 60;
        p.x += (p.vx + windSpeed * 0.3) * dt * 60;
        p.rot += p.vrot * dt * 60;
        if (p.y > h + 10) { p.y = -10; p.x = Math.random() * w; }
        if (p.x > w + 10) p.x = -10;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.ellipse(0, 0, p.size, p.size * 0.55, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    } else if (activeSeason === "cloudy") {
      for (const p of particles) {
        p.x += p.vx * dt * 60;
        if (p.x - p.r * 2 > w) p.x = -p.r * 2;
        const cy = p.y;
        const cx = p.x;
        const s = p.r * 0.55;
        ctx.save();
        ctx.fillStyle = `rgba(226, 232, 240, ${Math.min(0.14, p.alpha * 2.2)})`;
        ctx.beginPath();
        // Multi-lobe organic cloud silhouette (not a single blurry circle)
        ctx.arc(cx, cy, s * 0.7, 0, Math.PI * 2);
        ctx.arc(cx + s * 0.65, cy - s * 0.2, s * 0.85, 0, Math.PI * 2);
        ctx.arc(cx + s * 1.35, cy, s * 0.65, 0, Math.PI * 2);
        ctx.arc(cx + s * 0.65, cy + s * 0.25, s * 0.75, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
  }

  function loop(ts) {
    if (!enabled || !ctx) return;
    const dt = Math.min(0.05, (ts - (lastTime || ts)) / 1000);
    lastTime = ts;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (activeSeason === "winter") {
      updateWinter(dt);
      drawWinter();
    } else {
      updateAndDrawOtherSeasons(dt);
    }
    rafId = requestAnimationFrame(loop);
  }

  function resize() {
    if (!canvas) return;
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function start() {
    if (!enabled) return;
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.id = "vaaniWeatherCanvas";
      canvas.style.cssText = "position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:5;";
      document.body.appendChild(canvas);
      ctx = canvas.getContext("2d");
      resize();
    }
    initEntities();
    if (!rafId) {
      lastTime = performance.now();
      rafId = requestAnimationFrame(loop);
    }
  }

  function resume() {
    if (!enabled || !canvas || !ctx) return;
    if (!rafId) {
      lastTime = performance.now();
      rafId = requestAnimationFrame(loop);
    }
  }

  function stop() {
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (ctx && canvas) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
  }

  function setEnabled(val) {
    enabled = Boolean(val);
    localStorage.setItem(STORAGE_KEY_ENABLED, String(enabled));
    if (enabled) start();
    else stop();
  }

  function setMode(mode) {
    selectedMode = mode || "auto";
    localStorage.setItem(STORAGE_KEY_MODE, selectedMode);
    applyWeatherData(window.__vaaniLastWeather || null);
    if (enabled) initEntities();
  }

  // Event listeners
  window.addEventListener("resize", resize);
  window.addEventListener("mousemove", (e) => {
    const pt = toCanvasCoords(e.clientX, e.clientY);
    mouse.vx = pt.x - mouse.x;
    mouse.x = pt.x;
    mouse.y = pt.y;
    if (dragSnowman) {
      dragSnowman.x = pt.x + dragOffset.x;
      dragSnowman.baseY = pt.y + dragOffset.y;
      if (dragSnowman.minDragY === null || dragSnowman.baseY < dragSnowman.minDragY) {
        dragSnowman.minDragY = dragSnowman.baseY;
      }
      return;
    }
    if (dragBall) {
      dragBall.x = pt.x + dragOffset.x;
      dragBall.y = pt.y + dragOffset.y;
      dragBall.vx = e.movementX * 0.6;
      dragBall.vy = e.movementY * 0.6;
    }
  });
  window.addEventListener("mousedown", (e) => {
    if (!enabled || activeSeason !== "winter") return;
    const pt = toCanvasCoords(e.clientX, e.clientY);
    // Check Snowmen first (click/drag)
    for (const sm of snowmen) {
      if (Math.hypot(pt.x - sm.x, pt.y - (sm.baseY - sm.baseR)) <= sm.baseR + 14) {
        dragSnowman = sm;
        sm.state = "DRAGGING";
        sm.vy = 0;
        sm.dragStartY = sm.baseY;
        sm.minDragY = sm.baseY;
        sm.releaseY = null;
        sm.fallDistance = 0;
        dragOffset = { x: sm.x - pt.x, y: sm.baseY - pt.y };
        document.body.classList.add("vaani-snow-dragging");
        return;
      }
    }
    for (const b of snowballs) {
      if (Math.hypot(pt.x - b.x, pt.y - b.y) <= b.r + 10) {
        dragBall = b;
        dragBall._downX = pt.x;
        dragBall._downY = pt.y;
        dragBall.settled = false;
        dragOffset = { x: b.x - pt.x, y: b.y - pt.y };
        document.body.classList.add("vaani-snow-dragging");
        return;
      }
    }
    // Empty area near composer top edge: spawn a new snowball at the exact cursor position
    if (composerSurface && pt.x >= composerSurface.left && pt.x <= composerSurface.right && Math.abs(pt.y - composerSurface.top) < 48) {
      if (snowballs.length >= MAX_SNOWBALLS) snowballs.shift();
      spawnSnowball(pt.x, pt.y, 12);
    }
  });
  function releaseDraggedSnowman() {
    if (!dragSnowman) return;
    const groundY = composerSurface ? composerSurface.top : window.innerHeight;
    const bottomY = window.innerHeight - 8;
    const onComp = composerSurface && dragSnowman.x >= composerSurface.left && dragSnowman.x <= composerSurface.right;
    dragSnowman.releaseY = dragSnowman.baseY;
    const peakY = dragSnowman.minDragY !== null ? Math.min(dragSnowman.minDragY, dragSnowman.baseY) : dragSnowman.baseY;
    if (onComp && Math.abs(dragSnowman.baseY - groundY) <= 18) {
      dragSnowman.state = "HAPPY";
      dragSnowman.baseY = groundY;
      dragSnowman.vy = 0;
      dragSnowman.fallDistance = 0;
    } else if (dragSnowman.baseY >= bottomY - 14 && bottomY - peakY < HIGH_DROP_MIN_HEIGHT) {
      dragSnowman.state = "HAPPY";
      dragSnowman.baseY = bottomY;
      dragSnowman.vy = 0;
      dragSnowman.fallDistance = 0;
    } else {
      dragSnowman.state = "FALLING";
      dragSnowman.vy = 0.8;
    }
    dragSnowman = null;
  }

  window.addEventListener("mouseup", (e) => {
    releaseDraggedSnowman();
    if (dragBall) {
      const moved = Math.hypot(e.clientX - (dragBall._downX || e.clientX), e.clientY - (dragBall._downY || e.clientY));
      if (moved < 5 && dragBall.r >= 10) {
        const target = dragBall;
        snowballs = snowballs.filter((b) => b !== target);
        createSnowmanAt(target.x, target.r);
      }
      dragBall = null;
    }
    document.body.classList.remove("vaani-snow-dragging");
  });
  window.addEventListener("pointercancel", () => {
    releaseDraggedSnowman();
    dragBall = null;
    document.body.classList.remove("vaani-snow-dragging");
  });
  window.addEventListener("blur", () => {
    releaseDraggedSnowman();
    dragBall = null;
    document.body.classList.remove("vaani-snow-dragging");
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      hiddenAt = Date.now();
      stop();
    } else if (enabled) {
      if (hiddenAt && activeSeason === "winter") {
        const elapsedSec = Math.min(120, (Date.now() - hiddenAt) / 1000);
        for (let i = 0; i < PROFILE_BINS; i++) {
          snowProfile[i] = Math.min(26, (snowProfile[i] || 1) + elapsedSec * 0.04);
          bottomProfile[i] = Math.min(18, (bottomProfile[i] || 3) + elapsedSec * 0.02);
        }
      }
      hiddenAt = 0;
      resume();
    }
  });

  window.VaaniWeatherFX = {
    start,
    stop,
    setEnabled,
    setMode,
    resolveEffect,
    detectCalendarSeason,
    isEnabled: () => enabled,
    getMode: () => selectedMode,
    getActiveSeason: () => activeSeason,
    updateFromWeather: (w) => {
      window.__vaaniLastWeather = w;
      applyWeatherData(w);
      if (enabled) initEntities();
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { applyWeatherData(null); if (enabled) start(); });
  } else {
    applyWeatherData(null);
    if (enabled) start();
  }
})();
