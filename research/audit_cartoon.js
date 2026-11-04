const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
  p.on("pageerror", (e) => errs.push("PAGE-ERR: " + String(e).slice(0, 250)));
  p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") errs.push(m.type() + ": " + m.text().slice(0, 200)); });
  p.on("requestfailed", (r) => errs.push("REQ-FAIL: " + r.url().slice(-70) + " " + (r.failure() && r.failure().errorText)));
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1800);
  const audit = await p.evaluate(() => {
    const out = { shows: [] };
    document.querySelectorAll(".show-card").forEach((card) => {
      const name = card.querySelector(".show-name").textContent.trim().slice(0, 20);
      const eps = Array.from(card.querySelectorAll(".ep-card")).map((el) => el.textContent.trim());
      const titles = Array.from(card.querySelectorAll(".ep-card")).map((el) => el.title);
      // 找重复
      const dup = titles.filter((t, i) => titles.indexOf(t) !== i);
      out.shows.push({ name, count: eps.length, first: eps.slice(0, 3), last: eps.slice(-2), dupCount: dup.length, dupTitles: dup.slice(0, 3) });
    });
    out.totalEps = document.querySelectorAll(".ep-card").length;
    out.continueCard = !!document.querySelector("#continueCard");
    return out;
  });
  console.log(JSON.stringify(audit, null, 2));
  console.log("ERRORS:", errs.length ? errs.join("\n") : "none");
  await b.close();
})();
