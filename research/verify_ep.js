const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 180)));
  p.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 120)); });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1500);
  const list = await p.evaluate(() => ({
    showCards: document.querySelectorAll(".show-card").length,
    epCards: document.querySelectorAll(".ep-card").length,
    firstEp: document.querySelector(".ep-card") ? document.querySelector(".ep-card").textContent : "NONE",
    h1: document.querySelector("h1") ? document.querySelector("h1").textContent.trim() : "NONE",
  }));
  // 点第一集（冒险时光 S01E01）
  await p.click('.ep-card[data-show="adventure_time"][data-i="0"]');
  await p.waitForTimeout(2500);
  const play = await p.evaluate(() => {
    const v = document.querySelector("#playerZone video");
    return {
      video: !!v,
      src: v ? v.getAttribute("src") : "NONE",
      pill: document.querySelector("#playerZone .pill") ? document.querySelector("#playerZone .pill").textContent.trim() : "NONE",
      prevDisabled: document.querySelector("#prevEp") ? document.querySelector("#prevEp").disabled : null,
      nextDisabled: document.querySelector("#nextEp") ? document.querySelector("#nextEp").disabled : null,
      ready: v ? v.readyState : -1,
      duration: v && v.duration ? Math.round(v.duration) : 0,
    };
  });
  await p.screenshot({ path: path.join(process.cwd(), "research", "shots", "cartoon_episode.png") });
  console.log("LIST:", JSON.stringify(list));
  console.log("PLAY:", JSON.stringify(play));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await b.close();
})();
