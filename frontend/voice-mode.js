/* Vaani AI — Vaani Neural Energy (Full-Screen Theme-Aware Voice Mode) */
(function () {
  let overlay = null;
  let canvas = null;
  let ctx = null;
  let rafId = null;
  let audioCtx = null;
  let analyser = null;
  let micStream = null;
  let dataArray = null;
  let recognition = null;
  let voiceState = "idle"; // idle | listening | thinking | speaking | muted | error
  let isMuted = false;
  let lang = "en-IN";
  let abortCtrl = null;
  let phase = 0;

  function getThemeAccent() {
    const val = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
    return val || "#10B981";
  }

  function setStatus(st, msg) {
    voiceState = st;
    const el = document.getElementById("vvStateLabel");
    if (el) el.textContent = msg || st.toUpperCase();
  }

  function setTranscript(text) {
    const el = document.getElementById("vvTranscript");
    if (el) el.textContent = text;
  }

  function resizeCanvas() {
    if (!canvas) return;
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function buildOverlay() {
    if (overlay) return;
    overlay = document.createElement("div");
    overlay.id = "vaaniVoiceOverlay";
    overlay.style.cssText =
      "position:fixed;inset:0;z-index:95;display:none;flex-direction:column;align-items:center;justify-content:space-between;padding:28px 24px;background:radial-gradient(circle at 50% 50%, color-mix(in srgb, var(--accent, #10B981) 18%, #050711), #03040a 80%);backdrop-filter:blur(28px);color:#f8fafc;opacity:0;transform-origin:50% 100%;transform:translateY(100%) scale(0.08);transition:transform 0.55s cubic-bezier(0.22,1,0.36,1),opacity 0.35s ease;";
    overlay.innerHTML = `
      <canvas id="vaaniVoiceOrb" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;"></canvas>
      <div style="position:relative;z-index:2;display:flex;align-items:center;justify-content:space-between;width:100%;max-width:820px;">
        <span style="font-weight:700;letter-spacing:.16em;font-size:13px;color:var(--accent,#10B981);">VAANI NEURAL ENERGY</span>
        <span id="vvStateLabel" style="font-size:12px;padding:4px 12px;border-radius:999px;background:rgba(255,255,255,0.08);border:1px solid color-mix(in srgb,var(--accent,#10B981) 40%,transparent);">IDLE</span>
      </div>
      <div style="position:relative;z-index:2;flex:1;"></div>
      <div style="position:relative;z-index:2;width:100%;max-width:660px;text-align:center;">
        <p id="vvTranscript" style="min-height:44px;font-size:15px;line-height:1.5;color:#f1f5f9;margin:0 0 18px;">Speak naturally…</p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;">
          <button id="vvLangBtn" style="padding:9px 16px;border-radius:999px;border:1px solid rgba(255,255,255,0.18);background:rgba(255,255,255,0.08);color:#fff;cursor:pointer;">EN / HI</button>
          <button id="vvMuteBtn" style="padding:9px 18px;border-radius:999px;border:1px solid rgba(255,255,255,0.18);background:rgba(255,255,255,0.08);color:#fff;cursor:pointer;">Mute</button>
          <button id="vvInterruptBtn" style="padding:9px 18px;border-radius:999px;border:1px solid color-mix(in srgb,var(--accent,#10B981) 55%,transparent);background:color-mix(in srgb,var(--accent,#10B981) 25%,transparent);color:#fff;cursor:pointer;">Interrupt</button>
          <button id="vvCloseBtn" style="padding:9px 20px;border-radius:999px;border:none;background:#ef4444;color:#fff;font-weight:600;cursor:pointer;">End</button>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);
    canvas = document.getElementById("vaaniVoiceOrb");
    ctx = canvas.getContext("2d");
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);

    document.getElementById("vvLangBtn").onclick = () => {
      lang = lang === "en-IN" ? "hi-IN" : "en-IN";
      document.getElementById("vvLangBtn").textContent = lang === "en-IN" ? "EN (Switch HI)" : "HI (Switch EN)";
      if (voiceState === "listening") {
        try { recognition && recognition.stop(); } catch (_) {}
      }
    };
    document.getElementById("vvMuteBtn").onclick = toggleMute;
    document.getElementById("vvInterruptBtn").onclick = interruptAll;
    document.getElementById("vvCloseBtn").onclick = closeVoiceMode;
  }

  function getMicLevel() {
    if (!analyser || !dataArray || isMuted) return 0;
    analyser.getByteFrequencyData(dataArray);
    let sum = 0;
    for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
    return Math.min(1, sum / (dataArray.length * 85));
  }

  function drawOrb() {
    if (!ctx || !overlay || overlay.style.display === "none") return;
    phase += 0.035;
    const accent = getThemeAccent();
    const level = voiceState === "listening" ? getMicLevel() : voiceState === "speaking" ? (0.3 + Math.abs(Math.sin(phase * 2.4)) * 0.45) : 0.06;
    const w = canvas.width;
    const h = canvas.height;
    const cy = h * 0.5;

    ctx.clearRect(0, 0, w, h);

    // Multi-layer full-width horizontal flowing energy waves
    for (let layer = 0; layer < 4; layer++) {
      ctx.beginPath();
      const amp = (14 + level * 75) * (1 - layer * 0.18);
      const freq = 0.008 + layer * 0.003;
      const speed = phase * (1.8 + layer * 0.45);
      for (let x = 0; x <= w; x += 6) {
        const env = Math.sin((x / w) * Math.PI);
        const y = cy + Math.sin(x * freq - speed + layer) * amp * (0.4 + env * 0.8);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = accent;
      ctx.globalAlpha = 0.55 - layer * 0.11;
      ctx.lineWidth = 3 - layer * 0.4;
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // Luminous central energy core
    const coreR = 46 + level * 38 + Math.sin(phase) * 4;
    const grad = ctx.createRadialGradient(w / 2, cy, 4, w / 2, cy, coreR * 2.2);
    grad.addColorStop(0, "#ffffff");
    grad.addColorStop(0.25, accent);
    grad.addColorStop(1, "transparent");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(w / 2, cy, coreR * 2.2, 0, Math.PI * 2);
    ctx.fill();

    rafId = requestAnimationFrame(drawOrb);
  }

  async function initAudio() {
    if (micStream) return;
    micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const AC = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AC();
    const src = audioCtx.createMediaStreamSource(micStream);
    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 128;
    dataArray = new Uint8Array(analyser.frequencyBinCount);
    src.connect(analyser);
  }

  function interruptAll() {
    try { window.speechSynthesis && window.speechSynthesis.cancel(); } catch (_) {}
    if (abortCtrl) { try { abortCtrl.abort(); } catch (_) {} abortCtrl = null; }
    if (!isMuted) startListening();
  }

  function toggleMute() {
    isMuted = !isMuted;
    const btn = document.getElementById("vvMuteBtn");
    if (btn) btn.textContent = isMuted ? "Unmute" : "Mute";
    if (isMuted) {
      try { recognition && recognition.stop(); } catch (_) {}
      setStatus("muted", "MUTED");
    } else {
      startListening();
    }
  }

  async function askAI(promptText) {
    setStatus("thinking", "THINKING…");
    setTranscript(`You: "${promptText}"`);
    abortCtrl = new AbortController();
    const apiBase = window.API_BASE || "http://127.0.0.1:5288";
    try {
      const r = await fetch(`${apiBase}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: promptText, history: [], model: "Saturn" }),
        signal: abortCtrl.signal,
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const reader = r.body.getReader();
      const dec = new TextDecoder();
      let buf = "", full = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (const line of lines) {
          if (!line.startsWith("data:")) continue;
          const raw = line.slice(5).trim();
          if (raw === "[DONE]") break;
          try {
            const d = JSON.parse(raw);
            if (d.text) full += d.text;
          } catch (_) {}
        }
      }
      if (full.trim()) speakResponse(full.trim());
      else startListening();
    } catch (e) {
      if (e.name !== "AbortError") {
        setStatus("error", "CONNECTION ERROR");
        setTranscript(`Could not reach Vaani backend (${e.message}).`);
      }
    }
  }

  function speakResponse(text) {
    setStatus("speaking", "SPEAKING");
    setTranscript(text.slice(0, 260) + (text.length > 260 ? "…" : ""));
    if (!window.speechSynthesis) { startListening(); return; }
    window.speechSynthesis.cancel();
    const spokenText = String(text).replace(/\bVaani\b/gi, "Vaa-nee");
    const utter = new SpeechSynthesisUtterance(spokenText);
    utter.lang = lang;
    utter.onend = () => { if (overlay && overlay.style.display !== "none" && !isMuted) startListening(); };
    utter.onerror = () => { if (overlay && overlay.style.display !== "none" && !isMuted) startListening(); };
    window.speechSynthesis.speak(utter);
  }

  function startServerFallbackRecording() {
    if (!micStream || typeof MediaRecorder === "undefined") {
      setStatus("error", "SPEECH UNSUPPORTED");
      setTranscript("Browser SpeechRecognition & MediaRecorder are unavailable.");
      return;
    }
    setStatus("listening", "RECORDING (WHISPER)…");
    const chunks = [];
    const rec = new MediaRecorder(micStream);
    rec.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
    rec.onstop = async () => {
      if (!chunks.length || isMuted) return;
      setStatus("thinking", "TRANSCRIBING…");
      const blob = new Blob(chunks, { type: "audio/webm" });
      const fd = new FormData();
      fd.append("audio", blob, "voice.webm");
      fd.append("language", lang.startsWith("hi") ? "hi" : "en");
      try {
        const apiBase = window.API_BASE || "http://127.0.0.1:5288";
        const r = await fetch(`${apiBase}/api/voice/transcribe`, { method: "POST", body: fd });
        const d = await r.json();
        if (d.ok && d.text && d.text.trim()) askAI(d.text.trim());
        else startListening();
      } catch (_) {
        setStatus("error", "TRANSCRIBE FAILED");
      }
    };
    rec.start();
    setTimeout(() => { if (rec.state === "recording") rec.stop(); }, 5000);
  }

  function startListening() {
    if (isMuted || !overlay || overlay.style.display === "none") return;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      startServerFallbackRecording();
      return;
    }
    setStatus("listening", "LISTENING…");
    recognition = new SR();
    recognition.lang = lang;
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.onresult = (e) => {
      let final = "", interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) final += t;
        else interim += t;
      }
      if (interim) setTranscript(interim);
      if (final.trim()) {
        try { recognition.stop(); } catch (_) {}
        askAI(final.trim());
      }
    };
    recognition.onend = () => {
      if (voiceState === "listening" && !isMuted && overlay && overlay.style.display !== "none") {
        setTimeout(() => { if (voiceState === "listening" && !isMuted) startListening(); }, 200);
      }
    };
    recognition.onerror = (e) => {
      if (e.error === "not-allowed") {
        setStatus("error", "MIC DENIED");
        setTranscript("Microphone permission denied.");
      }
    };
    try { recognition.start(); } catch (_) {}
  }

  async function openVoiceMode() {
    buildOverlay();
    overlay.style.display = "flex";
    requestAnimationFrame(() => {
      overlay.style.opacity = "1";
      overlay.style.transform = "translateY(0) scale(1)";
    });
    isMuted = false;
    try {
      await initAudio();
      if (!rafId) rafId = requestAnimationFrame(drawOrb);
      startListening();
    } catch (e) {
      setStatus("error", "MIC UNAVAILABLE");
      setTranscript("Please allow microphone access to use Vaani Voice Mode.");
      if (!rafId) rafId = requestAnimationFrame(drawOrb);
    }
  }

  function closeVoiceMode() {
    if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
    try { recognition && recognition.stop(); } catch (_) {}
    try { window.speechSynthesis && window.speechSynthesis.cancel(); } catch (_) {}
    if (abortCtrl) { try { abortCtrl.abort(); } catch (_) {} abortCtrl = null; }
    if (micStream) { micStream.getTracks().forEach((t) => t.stop()); micStream = null; }
    if (audioCtx) { try { audioCtx.close(); } catch (_) {} audioCtx = null; }
    if (overlay) {
      overlay.style.opacity = "0";
      overlay.style.transform = "translateY(100%) scale(0.08)";
      setTimeout(() => { if (overlay) overlay.style.display = "none"; }, 350);
    }
    setStatus("idle", "IDLE");
  }

  window.openVoiceMode = openVoiceMode;
  window.closeVoiceMode = closeVoiceMode;
})();
