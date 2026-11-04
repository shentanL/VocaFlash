/* 发音挑战 — 听示范 → 录音 → 评分动画（mic_level 1-5）→ 即时重试；44 音素表 */
(function () {
  const app = $("app");
  const qs = new URLSearchParams(location.search);
  let deck = store.get("deck", "zhuanshengben");
  let deckTotal = 0, cur = null, voice = store.get("voice", "en-US-JennyNeural");
  let recording = false, recStart = 0, timerId = null;
  let audioCtx = null, mediaStream = null, processor = null, recChunks = [], recBlob = null;

  function renderShell() {
    app.innerHTML = '<div class="flex-between flex-wrap mb14"><button class="btn btn-ghost" id="prBack">' + icon("chevL", 15) + "返回教程</button></div>"
      + '<div class="page-head"><h1>发音挑战</h1>'
      + '<div class="sub">听示范 → 跟读 → MFCC 评分 · 44 音素全覆盖</div></div>'
      + '<div class="grid" style="grid-template-columns:1.1fr .9fr" id="mainGrid">'
      + '<div class="card rec-zone" id="recCard">'
      + '<div class="flex-between"><span class="pill blue" id="deckPill">' + esc(deck) + '</span>'
      + '<select class="select" id="voiceSel" style="width:auto;padding:6px 10px;font-size:12.5px"></select></div>'
      + '<div id="modeZone"></div>'
      + '<button class="rec-btn" id="recBtn" title="点击开始/停止录音">' + icon("mic", 34) + "</button>"
      + '<div class="fs12 dim" id="recHint">点麦克风开始跟读</div>'
      + '<div class="mono mt8" id="recTimer" style="color:var(--danger);min-height:24px"></div>'
      + '<div id="scoreZone" style="min-height:150px"></div>'
      + "</div>"
      + '<div class="card card-pad"><div class="card-title">' + icon("bulb", 16) + "评分说明</div>"
      + '<div class="fs13 dim" style="line-height:1.9">MFCC 声学特征 + DTW 对齐你的录音和标准发音的距离。<br>'
      + "· 90+ 接近母语<br>· 75-89 清晰可懂<br>· 60-74 多听慢速示范<br>· 60 以下 先拆分音素逐个练"
      + '</div><div class="fb-mnemonic mt14">' + icon("mic", 14)
      + ' 小技巧：先听一遍示范 → 跟读 2 遍 → 再录音评分，进步最快</div></div>'
      + "</div>"
      + '<div class="card card-pad mt20"><div class="card-title">' + icon("volume", 16) + '44 音素表 <span class="faint fs12">点任意音素听例词</span></div>'
      + '<div id="phZone">' + skeletonCards(3, 60) + "</div></div>";
    initVoices(); loadPhonemes();
    $("prBack").onclick = () => { location.href = "/tutorials"; };
    $("recBtn").onclick = toggleRec;
    renderWordMode();
  }
  function renderWordMode() {
    $("modeZone").innerHTML = '<div class="rec-word mt14" id="pWord">…</div>'
      + '<div class="fc-phonetic" id="pPhon"></div>'
      + '<div class="btn-row mt14" style="justify-content:center">'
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
    catch (e) { toast("无法访问麦克风：" + e.message, "err"); return; }
    recChunks = [];
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const src = audioCtx.createMediaStreamSource(mediaStream);
    processor = audioCtx.createScriptProcessor(4096, 1, 1);
    processor.onaudioprocess = (e) => recChunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
    src.connect(processor); processor.connect(audioCtx.destination);
    recording = true; recStart = performance.now();
    $("recBtn").classList.add("recording");
    $("recHint").textContent = "录音中，再点一次停止";
    $("scoreZone").innerHTML = "";
    timerId = setInterval(() => {
      $("recTimer").textContent = ((performance.now() - recStart) / 1000).toFixed(1) + " s";
    }, 100);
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
    $("recBtn").classList.remove("recording");
    $("recTimer").textContent = "";
    $("recHint").textContent = "评分中…";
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
      renderScore(r);
    } catch (e) { $("recHint").textContent = "评分失败：" + e.message; }
  }
  function renderScore(r) {
    const score = Math.round(r.score);
    const tone = score >= 85 ? "var(--ok)" : score >= 60 ? "var(--warn)" : "var(--danger)";
    let mics = "";
    for (let i = 1; i <= 5; i++) {
      mics += '<span data-m="' + i + '">' + icon("mic", 27) + "</span>";
    }
    $("scoreZone").innerHTML =
      '<div class="score-big num mt14" id="scoreNum" style="color:' + tone + '">0</div>'
      + '<div class="mic-meter" id="micMeter">' + mics + "</div>"
      + '<div class="fs14" style="font-weight:600">' + esc(r.feedback || "") + "</div>"
      + '<div class="fs12 faint mt8">你的 ' + r.duration_s + "s vs 参考 " + r.ref_duration_s + "s · MFCC 距离 " + r.mfcc_distance + "</div>";
    countUp($("scoreNum"), score, 800);
    // 麦克风逐个点亮（1-2 红 / 3 黄 / 4-5 绿）
    for (let i = 1; i <= Math.min(5, r.mic_level); i++) {
      setTimeout(() => {
        const el = $("micMeter").querySelector('[data-m="' + i + '"] svg');
        if (el) { el.classList.add("on"); if (i <= 2) el.classList.add("low"); else if (i === 3) el.classList.add("mid"); }
        sfx.play("tap");
      }, 200 + i * 160);
    }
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
        html += '<div class="fs12 dim mono" style="margin:10px 0 8px">' + title + "（" + arr.length + "）</div><div class='ph-grid'>";
        arr.forEach((p) => {
          html += '<div class="ph-tile" data-ipa="' + esc(p.ipa) + '" role="button" tabindex="0">'
            + '<div class="p-ipa">/' + esc(p.ipa) + '/</div><div class="p-word">' + esc(p.word || "") + '</div>'
            + '<div class="p-zh">' + esc(p.zh || p.name || "") + "</div></div>";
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

