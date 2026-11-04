const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const errs = [];
  // 1) 学习会话：进卡 → 翻面 → 看 ph-chips + 评级按钮
  const p1 = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  p1.on("pageerror", (e) => errs.push("study: " + String(e).slice(0, 200)));
  await p1.goto("http://127.0.0.1:8300/study", { waitUntil: "networkidle", timeout: 30000 });
  await p1.click("#modeNormal").catch(() => errs.push("study: no modeNormal btn"));
  await p1.waitForTimeout(1400);
  const s1 = await p1.evaluate(() => {
    const word = document.querySelector(".fc-word") ? document.querySelector(".fc-word").textContent : "NONE";
    const phon = document.querySelector(".fc-phonetic") ? document.querySelector(".fc-phonetic").textContent : "NONE";
    const hasRate = !!document.querySelector("#rateRow");
    const rateHidden = document.querySelector("#rateRow") ? document.querySelector("#rateRow").classList.contains("hidden-row") : null;
    return { word, phon, hasRate, rateHidden, fcFront: !!document.querySelector("#fcFront") };
  });
  await p1.click("#fcard").catch(() => {});
  await p1.waitForTimeout(700);
  const s2 = await p1.evaluate(() => {
    const chips = Array.from(document.querySelectorAll(".ph-chip")).map((c) => c.textContent.trim()).slice(0, 6);
    const meaning = document.querySelector(".fc-meaning") ? document.querySelector(".fc-meaning").textContent.slice(0, 40) : "NONE";
    const rateVisible = !document.querySelector("#rateRow").classList.contains("hidden-row");
    return { chips, meaning, rateVisible, hasMnemonic: !!document.querySelector(".fc-mnemonic") };
  });
  // 点评级按钮，看反馈
  await p1.click(".rate-btn.r-yes").catch(() => {});
  await p1.waitForTimeout(900);
  const s3 = await p1.evaluate(() => ({
    streak: document.querySelector("#streakNum") ? document.querySelector("#streakNum").textContent : "N/A",
    nextWord: document.querySelector(".fc-word") ? document.querySelector(".fc-word").textContent : "DONE",
  }));
  console.log("STUDY-CARD:", JSON.stringify(s1));
  console.log("STUDY-FLIPPED:", JSON.stringify(s2));
  console.log("STUDY-AFTER-ANSWER:", JSON.stringify(s3));

  // 2) 词库详情弹层
  const p2 = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  p2.on("pageerror", (e) => errs.push("vocab: " + String(e).slice(0, 200)));
  await p2.goto("http://127.0.0.1:8300/vocab", { waitUntil: "networkidle", timeout: 30000 });
  await p2.waitForTimeout(1400);
  await p2.click(".word-card").catch(() => errs.push("vocab: no word-card"));
  await p2.waitForTimeout(600);
  const v1 = await p2.evaluate(() => {
    const m = document.querySelector(".modal");
    return m ? {
      word: m.querySelector(".tac div") ? m.querySelector(".tac div").textContent : "NONE",
      hasMnemonic: !!m.querySelector(".fc-mnemonic"),
      hasPlayBtn: !!m.querySelector("#mPlay"),
      hasCartoonBtn: !!m.querySelector("#mCartoonBtn"),
      chips: Array.from(m.querySelectorAll(".ph-chip")).map((c) => c.textContent.trim()).slice(0, 4),
    } : "NO MODAL";
  });
  console.log("VOCAB-MODAL:", JSON.stringify(v1));
  // 3) 错题重练区存在（空态合理）+ 练习页点开语法练习
  const p3 = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  p3.on("pageerror", (e) => errs.push("practice: " + String(e).slice(0, 200)));
  await p3.goto("http://127.0.0.1:8300/practice", { waitUntil: "networkidle", timeout: 30000 });
  await p3.waitForTimeout(1000);
  await p3.click("#gMicro").catch(() => errs.push("practice: no gMicro"));
  await p3.waitForTimeout(1200);
  const q = await p3.evaluate(() => ({
    qStem: document.querySelector(".q-stem") ? document.querySelector(".q-stem").textContent.slice(0, 50) : "NONE",
    opts: document.querySelectorAll(".opt").length,
    hintBtn: !!document.querySelector("#hintBtn"),
    pText: document.querySelector("#pText") ? document.querySelector("#pText").textContent : "N/A",
  }));
  console.log("PRACTICE-Q:", JSON.stringify(q));
  await p3.click(".opt").catch(() => {});
  await p3.waitForTimeout(1200);
  const q2 = await p3.evaluate(() => ({
    fb: !!document.querySelector(".fb-panel"),
    nextBtn: !!document.querySelector("#nextBtn"),
    summaryBtn: !!document.querySelector("#summaryBtn"),
  }));
  console.log("PRACTICE-ANSWER:", JSON.stringify(q2));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await browser.close();
})();
