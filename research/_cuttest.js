const fs = require("fs");
(async () => {
  // 找一个离所有缓存片段都 >8s 的台词（触发真实截取）
  const ep = await (await fetch("http://127.0.0.1:8300/api/cartoon/episode?key=adventure_time%2FAT_S01E03&limit=3000")).json();
  const lines = (ep.lines || []).filter(l => l.start != null && l.end > l.start);
  const files = fs.readdirSync("D:/远程传输/VocaFlash/backend/media_audio").filter(f => f.includes("AT_S01E03"));
  const starts = [];
  for (const f of files) { const m = f.match(/_(\d+)-(\d+)\.mp3$/); if (m) starts.push(parseFloat(m[1])); }
  let chosen = null, bestGap = 0;
  for (const l of lines) {
    const gap = starts.length ? Math.min(...starts.map(s => Math.abs(s - l.start))) : 999;
    if (gap > bestGap) { bestGap = gap; chosen = l; }
  }
  console.log("test line start=" + chosen.start.toFixed(1) + " end=" + chosen.end.toFixed(1) + " gap=" + bestGap.toFixed(1) + "s");
  const t0 = Date.now();
  const r = await fetch("http://127.0.0.1:8300/api/cartoon/audio?key=adventure_time%2FAT_S01E03&start=" + chosen.start + "&end=" + chosen.end);
  const j = await r.json();
  console.log("TRUE on-demand cut: " + (Date.now()-t0) + "ms  url=" + (j.url || JSON.stringify(j)));
  const t1 = Date.now();
  const r2 = await fetch("http://127.0.0.1:8300/api/cartoon/audio?key=adventure_time%2FAT_S01E03&start=" + chosen.start + "&end=" + chosen.end);
  await r2.json();
  console.log("cached after: " + (Date.now()-t1) + "ms");
})().catch(e => { console.log("ERR " + e.message); process.exit(1); });