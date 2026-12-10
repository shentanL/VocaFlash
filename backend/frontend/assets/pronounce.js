/* 发音挑战 — 听示范 → 录音 → 评分动画（mic_level 1-5）→ 即时重试；44 音素表 */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let deck = store.get("deck", "zhuanshengben");
  let deckTotal = 0, cur = null, voice = store.get("voice", "en-US-JennyNeural");
  let recording = false, recStart = 0, timerId = null;
  let audioCtx = null, mediaStream = null, processor = null, recChunks = [], recBlob = null;
  /* 录音状态机：待录音 → 录音中 → 评分中；每次切换写进 #vfLive 供读屏播报 */
  const REC_TEXT = { idle: "待录音", rec: "录音中", score: "评分中…" };
  function setRecState(s) {
    const btn = $("recBtn"), st = $("recState");
    if (st) { st.textContent = REC_TEXT[s]; st.className = "pr-state pr-state--" + s; }
    if (btn) {
      btn.classList.toggle("is-rec", s === "rec");
      btn.setAttribute("aria-pressed", s === "rec" ? "true" : "false");
      btn.setAttribute("aria-label", s === "rec" ? "停止录音" : "开始录音");
      btn.innerHTML = icon(s === "rec" ? "stop" : "mic", 34);
    }
    if (window.VF && VF.live) VF.live.say(REC_TEXT[s]);
  }

  function renderShell() {
    app.innerHTML = '<div class="pr-tools"><button class="btn btn-ghost" id="prBack">' + icon("chevL", 15) + "返回教程</button></div>"
      + '<div class="page-head"><h1>发音挑战</h1>'
      + '<div class="sub">听示范 → 跟读 → MFCC 评分 · 44 音素全覆盖</div></div>'
      + '<div class="pr-grid" id="mainGrid">'
      + '<section class="card pr-rec" id="recCard" aria-label="录音评分">'
      + '<div class="pr-rec__top"><span class="pill blue" id="deckPill">' + esc(deck) + '</span>'
      + '<select class="select pr-voice" id="voiceSel" aria-label="示范语音"></select></div>'
      + '<div id="modeZone"></div>'
      + '<span class="pr-state pr-state--idle" id="recState">待录音</span>'
      + '<button type="button" class="rec-btn" id="recBtn" title="点击开始/停止录音" aria-label="开始录音" aria-pressed="false">' + icon("mic", 34) + "</button>"
      + '<div class="pr-rec__hint" id="recHint">点麦克风开始跟读</div>'
      + '<div class="mono pr-rec__timer" id="recTimer"></div>'
      + '<div id="scoreZone" class="pr-scorezone"></div>'
      + "</section>"
      + '<aside class="card card-pad pr-help"><div class="card-title">' + icon("bulb", 16) + "评分说明</div>"
      + '<div class="pr-help__list">MFCC 声学特征 + DTW 对齐你的录音和标准发音的距离。<br>'
      + "· 90+ 接近母语<br>· 75-89 清晰可懂<br>· 60-74 多听慢速示范<br>· 60 以下 先拆分音素逐个练"
      + '</div><div class="fb-mnemonic mt14">' + icon("mic", 14)
      + ' 小技巧：先听一遍示范 → 跟读 2 遍 → 再录音评分，进步最快</div></aside>'
      + "</div>"
      + '<section class="card card-pad mt20"><div class="card-title">' + icon("volume", 16) + '44 音素表 <span class="faint fs12">点任意音素听例词</span></div>'
      + '<div id="phZone">' + skeletonCards(3, 60) + "</div></section>";
    initVoices(); loadPhonemes();
    $("prBack").onclick = () => { location.href = "/tutorials"; };
    $("recBtn").onclick = toggleRec;
    renderWordMode();
  }
  function renderWordMode() {
    $("modeZone").innerHTML = '<div class="rec-word" id="pWord">…</div>'
      + '<div class="fc-phonetic" id="pPhon"></div>'
      + '<div class="pr-listen">'
      + '<button class="btn btn-ghost" id="listenBtn">' + icon("volume", 15) + "常速</button>"
      + '<button class="btn btn-ghost" id="listenSlowBtn">' + icon("headphones", 15) + "慢速</button>"
      + '<button class="btn btn-ghost" id="nextWordBtn">' + icon("refresh", 14) + "换一个</button>"
      + "</div>";
    pickWord();
    $("listenBtn").onclick = () => cur && speak(cur.word);
    $("listenSlowBtn").onclick = () => cur && speak(cur.word, { rate: "-30%" });
    $("nextWordBtn").onclick = () => { sfx.play("tap"); pickWord(); };
  }

  function initVoices() {
    apiGet("/api/speech/voices").then((v) => {
      let opts = "";
      Object.keys(v.voices).forEach((k) => {
        opts += '<option value="' + esc(k) + '"' + (k === voice ? " selected" : "") + ">" + esc(v.voices[k]) + "</option>";
      });
      $("voiceSel").innerHTML = opts;
      if (!v.voices[voice]) voice = v.default;
      $("voiceSel").value = voice;
      $("voiceSel").onchange = (e) => { voice = e.target.value; store.set("voice", voice); };
    }).catch(() => {});
    apiGet("/api/decks").then((d) => {
      const dk = d.decks.find((x) => x.key === deck) || d.decks[0];
      deck = dk.key; deckTotal = dk.total_words;
      $("deckPill").textContent = dk.name;
    }).catch(() => {});
  }

  async function pickWord() {
    const w0 = qs.get("word");
    try {
      let w;
      if (w0 && !cur) {
        const r = await apiGet("/api/words/" + deck + "/search?q=" + encodeURIComponent(w0));
        w = (r.words || [])[0];
      }
      if (!w) {
        if (!deckTotal) { const d = await apiGet("/api/decks"); deckTotal = (d.decks.find((x) => x.key === deck) || d.decks[0]).total_words; }
        const off = Math.floor(Math.random() * Math.max(1, deckTotal));
        const r = await apiGet("/api/words/" + deck + "?limit=1&offset=" + off);
        w = r.words[0];
      }
      cur = w;
      $("pWord").textContent = w.word;
      $("pPhon").textContent = "/" + mainPhonetic(w.phonetic) + "/";
      $("scoreZone").innerHTML = "";
      recBlob = null;
    } catch (e) { toast(e.message, "err"); }
  }

  /* ---------- 录音（Web Audio 编码 WAV —— MediaRecorder 的 webm 后端读不了） ---------- */
  async function toggleRec() {
    if (recording) { stopRec(); return; }
    if (!cur) return;
    try { mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) {
      toast("无法访问麦克风：" + e.message, "err");
      renderMicError(e.message);
      return;
    }
    recChunks = [];
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const src = audioCtx.createMediaStreamSource(mediaStream);
    processor = audioCtx.createScriptProcessor(4096, 1, 1);
    processor.onaudioprocess = (e) => recChunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
    src.connect(processor); processor.connect(audioCtx.destination);
    recording = true; recStart = performance.now();
    setRecState("rec");
    $("recHint").textContent = "录音中，再点一次停止";
    $("scoreZone").innerHTML = "";
    timerId = setInterval(() => {
      $("recTimer").textContent = ((performance.now() - recStart) / 1000).toFixed(1) + " s";
    }, 100);
  }
  /* 麦克风被拒绝/不可用 → c-state--error + 重试（提示语复用现有文案） */
  function renderMicError(msg) {
    const z = $("scoreZone");
    if (!z) return;
    const title = "无法访问麦克风：" + (msg || "");
    const action = '<button type="button" class="btn" id="micRetry">' + icon("refresh", 15) + "重试</button>";
    z.innerHTML = (window.VF && VF.ui && VF.ui.state)
      ? VF.ui.state("error", { title: title, reason: "点麦克风开始跟读", action: action })
      : '<div class="fb-panel bad">' + esc(title) + "</div>" + action;
    const b = $("micRetry");
    if (b) b.onclick = () => { sfx.play("tap"); toggleRec(); };
    if (window.VF && VF.live) VF.live.say(title);
  }
  function stopRec() {
    if (!audioCtx) return;
    clearInterval(timerId);
    const sr = audioCtx.sampleRate;
    const total = recChunks.reduce((s, c) => s + c.length, 0);
    const merged = new Float32Array(total);
    let off = 0;
    for (const c of recChunks) { merged.set(c, off); off += c.length; }
    recBlob = encodeWav(merged, sr);
    processor.disconnect(); mediaStream.getTracks().forEach((t) => t.stop());
    audioCtx.close(); audioCtx = null;
    recording = false;
    $("recTimer").textContent = "";
    $("recHint").textContent = "评分中…";
    setRecState("score");
    scoreNow();
  }
  function encodeWav(samples, sampleRate) {
    const buf = new ArrayBuffer(44 + samples.length * 2), v = new DataView(buf);
    const ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
    ws(0, "RIFF"); v.setUint32(4, 36 + samples.length * 2, true); ws(8, "WAVE");
    ws(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, sampleRate, true); v.setUint32(28, sampleRate * 2, true);
    v.setUint16(32, 2, true); v.setUint16(34, 16, true); ws(36, "data"); v.setUint32(40, samples.length * 2, true);
    let o = 44;
    for (let i = 0; i < samples.length; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7FFF, true); o += 2;
    }
    return new Blob([buf], { type: "audio/wav" });
  }

  /* ---------- 评分 + 动画反馈 ---------- */
  async function scoreNow() {
    if (!recBlob || !cur) return;
    const fd = new FormData();
    fd.append("word", cur.word);
    if (cur.text) fd.append("text", cur.text);
    fd.append("voice", voice);
    fd.append("file", recBlob, "rec.wav");
    try {
      const r = await apiUpload("/api/speech/score", fd);
      $("recHint").textContent = "点麦克风再试一次";
      setRecState("idle");
      renderScore(r);
    } catch (e) {
      $("recHint").textContent = "评分失败：" + e.message;
      setRecState("idle");
      toast("评分失败：" + e.message, "err");
    }
  }
  /* 分数档位文案：直接复用「评分说明」里的四档，不新增文案 */
  function levelOf(score) {
    if (score >= 90) return "90+ 接近母语";
    if (score >= 75) return "75-89 清晰可懂";
    if (score >= 60) return "60-74 多听慢速示范";
    return "60 以下 先拆分音素逐个练";
  }
  function renderScore(r) {
    const score = Math.round(r.score);
    const cls = score >= 85 ? "is-ok" : score >= 60 ? "is-warn" : "is-danger";
    const level = levelOf(score);
    let mics = "";
    for (let i = 1; i <= 5; i++) {
      mics += '<span data-m="' + i + '">' + icon("mic", 27) + "</span>";
    }
    $("scoreZone").innerHTML =
      '<div class="pr-score' + (score >= 85 ? " is-high" : "") + '">'
      + '<div class="score-big num pr-score__num ' + cls + '" id="scoreNum">0</div>'
      + '<div class="pr-score__level" id="scoreLevel">' + esc(level) + "</div>"
      + '<div class="goal-bar pr-score__bar" role="progressbar" aria-valuenow="' + score + '" aria-valuemin="0" aria-valuemax="100" aria-label="发音评分">'
      + '<div class="goal-fill" id="scoreBar" style="width:0%"></div></div>'
      + '<div class="mic-meter" id="micMeter" aria-hidden="true">' + mics + "</div>"
      + '<div class="pr-score__fb">' + esc(r.feedback || "") + "</div>"
      + '<div class="pr-score__meta">你的 ' + r.duration_s + "s vs 参考 " + r.ref_duration_s + "s · MFCC 距离 " + r.mfcc_distance + "</div></div>";
    countUp($("scoreNum"), score, 800);
    const bar = $("scoreBar");
    if (bar) setTimeout(() => { bar.style.width = score + "%"; }, 30);
    // 麦克风逐个点亮（1-2 红 / 3 黄 / 4-5 绿）
    for (let i = 1; i <= Math.min(5, r.mic_level); i++) {
      setTimeout(() => {
        const el = $("micMeter").querySelector('[data-m="' + i + '"] svg');
        if (el) { el.classList.add("on"); if (i <= 2) el.classList.add("low"); else if (i === 3) el.classList.add("mid"); }
        sfx.play("tap");
      }, 200 + i * 160);
    }
    if (window.VF && VF.live) VF.live.say("评分 " + score + " 分 · " + level);
    if (score >= 85) { sfx.play("levelup"); burstOn($("scoreNum")); }
    else if (score < 60) { toast("先点慢速听一遍，再录", ""); }
  }

  /* ---------- 44 音素 ---------- */
  function loadPhonemes() {
    apiGet("/api/phonetics").then((d) => {
      
      const vowels = d.vowels || [];
      const cons = d.consonants || [];
      let html = "";
      const group = (title, arr) => {
        if (!arr.length) return;
        html += '<div class="pr-ph__title">' + title + "（" + arr.length + "）</div><div class='ph-grid'>";
        arr.forEach((p) => {
          html += '<button type="button" class="ph-tile" data-ipa="' + esc(p.ipa) + '">'
            + '<span class="p-ipa">/' + esc(p.ipa) + '/</span><span class="p-word">' + esc(p.word || "") + "</span>"
            + '<span class="p-zh">' + esc(p.zh || p.name || "") + "</span></button>";
        });
        html += "</div>";
      };
      group("元音", vowels); group("辅音", cons);
      $("phZone").innerHTML = html || emptyState("alert", "音素加载为空", "");
      document.querySelectorAll(".ph-tile").forEach((t) => {
        t.onclick = () => {
          const _pa = new Audio(API + "/api/phonetics/audio?ipa=" + encodeURIComponent(t.dataset.ipa) + "&voice=" + encodeURIComponent(voice)); wireAudio(_pa); resumeAudio(); _pa.play().catch(() => {});
          sfx.play("tap");
        };
      });
    }).catch(() => { $("phZone").innerHTML = emptyState("alert", "音素加载失败", ""); });
  }

  renderShell();
})();

