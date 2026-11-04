const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
  p.on("pageerror", (e) => errs.push("PAGE: " + String(e).slice(0, 180)));
  p.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE: " + m.text().slice(0, 140)); });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1000);
  const shell = await p.evaluate(() => ({
    h1: document.querySelector("h1") ? document.querySelector("h1").textContent.trim() : "NONE",
    chips: document.querySelectorAll("#hotChips .chip").length,
    empty: !!document.querySelector(".empty"),
    nav: Array.from(document.querySelectorAll(".navlink")).map((a) => a.textContent.trim()).join(","),
  }));
  // 搜索 pizza
  await p.fill("#q", "royal promise");
  await p.click("#goBtn");
  await p.waitForTimeout(1600);
  const results = await p.evaluate(() => ({
    cards: document.querySelectorAll(".card.wrong-card").length,
    firstLine: document.querySelector(".card.wrong-card .wrong-q") ? document.querySelector(".card.wrong-card .wrong-q").textContent.slice(0, 60) : "NONE",
    playBtns: document.querySelectorAll('[data-act="play"]').length,
    ttsBtns: document.querySelectorAll('[data-act="tts"]').length,
  }));
  // 点第一个"原声片段"（如果有）
  const hasPlay = await p.$('[data-act="play"]');
  let player = "no-play-btn";
  if (hasPlay) {
    await p.click('[data-act="play"]');
    await p.waitForTimeout(1500);
    player = await p.evaluate(() => ({
      audio: !!document.querySelector("#playerZone audio"),
      src: document.querySelector("#playerZone audio") ? document.querySelector("#playerZone audio").getAttribute("src") : "NONE",
      label: document.querySelector("#playerZone .pill") ? document.querySelector("#playerZone .pill").textContent.trim() : "NONE",
    }));
  }
  // 跟读按钮（TTS）
  await p.click('[data-act="tts"]').catch(() => {});
  await p.waitForTimeout(1200);
  // 随机一句
  await p.click("#randBtn");
  await p.waitForTimeout(1500);
  const rand = await p.evaluate(() => {
    const c = document.querySelector(".card.wrong-card .wrong-q");
    return c ? c.textContent.slice(0, 60) : "NONE";
  });
  console.log("SHELL:", JSON.stringify(shell));
  console.log("RESULTS:", JSON.stringify(results));
  console.log("PLAYER:", JSON.stringify(player));
  console.log("RANDOM:", rand);
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await b.close();
})();
