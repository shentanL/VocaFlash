const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 150)));
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(800);
  await p.fill("#q", "royal promise");
  await p.click("#goBtn");
  await p.waitForTimeout(1500);
  await p.click('[data-act="play"]');
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => {
    const v = document.querySelector("#playerZone video");
    return {
      video: !!v,
      src: v ? v.getAttribute("src") : "NONE",
      label: document.querySelector("#playerZone .pill") ? document.querySelector("#playerZone .pill").textContent.trim() : "NONE",
      line: document.querySelector("#playerZone div[style*='15px']") ? document.querySelector("#playerZone div[style*='15px']").textContent : "NONE",
    };
  });
  console.log(JSON.stringify(r, null, 2), "| ERR:", errs.length ? errs.join("|") : "none");
  await b.close();
})();
