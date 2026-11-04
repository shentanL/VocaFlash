# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/app.css'
t = open(p, encoding='utf-8').read()
HOME_CSS = r'''

/* ============================================================
   首页视觉大洗牌 v2 — 深蓝夜空 × 金色航标
   动态极光背景 / 玻璃拟态主卡 / 发光航道 / 逐层浮现
   ============================================================ */
.home-stage { position: relative; min-height: 70vh; }

/* ---------- 动态极光背景（三层光晕缓慢漂移） ---------- */
.home-stage .aurora { position: fixed; border-radius: 50%; pointer-events: none; filter: blur(90px); opacity: .5; z-index: 0; }
.home-stage .aurora.a1 { width: 620px; height: 620px; left: -180px; top: -120px;
  background: radial-gradient(circle, rgba(127,178,217,.5), transparent 65%);
  animation: auroraDrift 26s ease-in-out infinite alternate; }
.home-stage .aurora.a2 { width: 520px; height: 520px; right: -140px; top: 140px;
  background: radial-gradient(circle, rgba(232,168,56,.42), transparent 65%);
  animation: auroraDrift 32s ease-in-out infinite alternate-reverse; }
.home-stage .aurora.a3 { width: 460px; height: 460px; left: 32%; bottom: -140px;
  background: radial-gradient(circle, rgba(88,204,2,.16), transparent 65%);
  animation: auroraDrift 38s ease-in-out infinite alternate; }
@keyframes auroraDrift {
  0%   { transform: translate(0,0) scale(1); }
  50%  { transform: translate(46px,-34px) scale(1.14); }
  100% { transform: translate(-30px,28px) scale(.94); }
}

/* ---------- 问候头 ---------- */
.home-hero-head { position: relative; z-index: 1; text-align: center; padding: 26px 0 20px; }
.greet-line { display: inline-flex; align-items: center; gap: 12px; }
.greet-dot { width: 10px; height: 10px; border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, var(--accent-hi), var(--accent));
  box-shadow: 0 0 12px rgba(232,168,56,.85); animation: dotBreathe 3s ease-in-out infinite; }
@keyframes dotBreathe { 0%,100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.35); opacity: .75; } }
.greet-word { font-family: var(--head); font-size: 34px; font-weight: 800; letter-spacing: 1px;
  background: linear-gradient(120deg, #f4e6c4, var(--accent-hi) 40%, #d9a54a 70%, #f6e8c8);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  text-shadow: 0 0 34px rgba(232,168,56,.22); }
.greet-sub { margin-top: 8px; color: var(--dim); font-size: 13.5px; letter-spacing: .4px; }

/* ---------- 倒计时横幅（终点灯塔） ---------- */
.cd-banner.home-reveal { position: relative; z-index: 1; overflow: hidden; margin-bottom: 16px;
  display: flex; align-items: center; gap: 18px; padding: 18px 24px; border-radius: 20px;
  background: linear-gradient(120deg, rgba(232,168,56,.14), rgba(127,178,217,.08) 60%, rgba(232,168,56,.06));
  border: 1px solid rgba(232,168,56,.38); box-shadow: 0 0 0 1px rgba(232,168,56,.08) inset,
    0 18px 40px rgba(0,0,0,.35); }
.cd-banner .cd-orbit { position: absolute; width: 210px; height: 210px; right: -70px; top: -80px;
  border-radius: 50%; background: radial-gradient(circle, rgba(232,168,56,.25), transparent 62%);
  animation: orbitSpin 14s linear infinite; }
@keyframes orbitSpin { to { transform: rotate(360deg); } }
.cd-banner .cd-n { font-size: 46px; font-weight: 800; color: var(--accent-hi); line-height: 1;
  text-shadow: 0 0 26px rgba(232,168,56,.6); position: relative; z-index: 1; }
.cd-banner .cd-t { font-size: 16px; font-weight: 800; color: var(--text); position: relative; z-index: 1; }
.cd-banner .cd-s { font-size: 12.5px; color: var(--dim); margin-top: 3px; position: relative; z-index: 1; }
.cd-banner > svg { position: relative; z-index: 1; color: var(--accent); }

/* ---------- 主面板（玻璃拟态） ---------- */
.home-panel { position: relative; z-index: 1; border-radius: 24px; margin-bottom: 16px;
  background: linear-gradient(165deg, rgba(19,28,40,.92), rgba(11,16,24,.88));
  border: 1px solid rgba(127,178,217,.16);
  box-shadow: 0 24px 60px rgba(0,0,0,.45), 0 0 0 1px rgba(255,255,255,.02) inset;
  backdrop-filter: blur(6px); overflow: hidden; }
.main-panel { padding: 30px 30px 26px; text-align: center; }
.main-panel .panel-glow { position: absolute; width: 420px; height: 220px; left: 50%; top: -140px;
  transform: translateX(-50%); background: radial-gradient(ellipse, rgba(232,168,56,.16), transparent 66%);
  pointer-events: none; }
.kicker { display: flex; align-items: center; justify-content: center; gap: 12px;
  color: var(--accent); font-size: 12.5px; font-weight: 800; letter-spacing: 2.4px; }
.kicker-line { width: 34px; height: 1px; background: linear-gradient(90deg, transparent, var(--accent)); }
.kicker-line:last-child { background: linear-gradient(90deg, var(--accent), transparent); }
.main-title { font-family: var(--head); font-size: 30px; font-weight: 800; margin: 12px 0 4px;
  letter-spacing: .6px; text-wrap: balance; }
.main-desc { color: var(--dim); font-size: 14px; max-width: 560px; margin: 10px auto 6px; line-height: 1.75; }
.home-welcome { display: inline-flex; align-items: center; gap: 7px; margin: 10px auto 0;
  padding: 9px 16px; border-radius: 999px; font-size: 13px; font-weight: 700;
  color: var(--ok-hi); background: rgba(88,204,2,.1); border: 1px solid rgba(88,204,2,.32); }
.home-welcome svg { color: var(--ok); }

/* ---------- 发光航道（通关路径） ---------- */
.home-path { justify-content: center; flex-wrap: wrap; gap: 2px; padding: 18px 4px 8px; }
.home-path .path-node { min-width: 58px; }
.home-path .path-dot { width: 38px; height: 38px; border-radius: 50%;
  background: radial-gradient(circle at 32% 28%, rgba(24,34,47,.9), rgba(10,14,20,.95));
  border: 2px solid var(--border-strong); box-shadow: 0 6px 16px rgba(0,0,0,.4); }
.home-path .path-node.cur .path-dot { border-color: var(--accent);
  background: radial-gradient(circle at 32% 26%, rgba(232,168,56,.4), rgba(140,95,20,.55));
  box-shadow: 0 0 22px rgba(232,168,56,.65), 0 0 0 4px rgba(232,168,56,.14); }
.home-path .path-node.done .path-dot { border-color: var(--ok);
  background: radial-gradient(circle at 32% 26%, rgba(88,204,2,.32), rgba(30,80,10,.5));
  box-shadow: 0 0 16px rgba(88,204,2,.4); }
.home-path .path-node.locked .path-dot { opacity: .5; filter: saturate(.4); }
.home-path .path-badge { font-size: 12px; font-weight: 800; }
.home-path .path-name { font-size: 11px; }
.home-path .path-link { width: 26px; height: 3px; border-radius: 2px; margin-bottom: 27px;
  background: linear-gradient(90deg, var(--border-strong), var(--border)); }
.home-path .path-link.done { background: linear-gradient(90deg, rgba(88,204,2,.7), rgba(88,204,2,.25)); }

/* ---------- 已诊断：关卡徽章 / 任务框 / 操作行 ---------- */
.stage-badge { display: inline-flex; align-items: center; gap: 10px; margin-top: 4px;
  padding: 7px 14px; border-radius: 999px; background: rgba(232,168,56,.1);
  border: 1px solid rgba(232,168,56,.35); font-size: 12.5px; font-weight: 800; }
.stage-badge .sb-num { width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center;
  background: linear-gradient(180deg, var(--accent-hi), var(--accent)); color: #3a2a05; font-weight: 800; }
.stage-badge .sb-tag { color: var(--accent-hi); }
.stage-badge .sb-score { color: var(--dim); font-weight: 700; }
.why-box { margin: 12px auto 0; max-width: 620px; padding: 10px 16px; border-radius: 14px;
  text-align: left; font-size: 13px; color: var(--dim); line-height: 1.7;
  background: rgba(232,168,56,.07); border: 1px solid rgba(232,168,56,.22); }
.why-box svg { color: var(--accent); vertical-align: -3px; margin-right: 5px; }
.home-quest { max-width: 620px; margin: 14px auto 0; text-align: left; border-radius: 16px;
  background: linear-gradient(160deg, rgba(24,34,47,.9), rgba(15,22,32,.9));
  border: 1px solid rgba(127,178,217,.2); box-shadow: 0 12px 30px rgba(0,0,0,.35); }
.home-quest .quest-label { font-weight: 800; color: var(--accent-hi); }
.quest-actions { display: flex; justify-content: center; gap: 10px; margin-top: 18px; flex-wrap: wrap; }
.meta-line { margin-top: 14px; color: var(--faint); font-size: 12px; }
.home-cta { min-width: 280px; font-size: 16px; padding: 14px 24px;
  background: linear-gradient(180deg, var(--accent-hi), var(--accent) 55%, #d99b28);
  box-shadow: 0 6px 0 var(--accent-edge), 0 14px 34px rgba(232,168,56,.35); }

/* ---------- 单词补给卡（轻量玻璃条） ---------- */
.supply-panel { padding: 18px 22px; border-radius: 18px;
  background: linear-gradient(160deg, rgba(19,28,40,.72), rgba(11,16,24,.72));
  border: 1px solid rgba(127,178,217,.12); }
.supply-title { font-size: 15px; font-weight: 800; font-family: var(--head);
  display: flex; align-items: center; gap: 8px; }
.supply-title svg { color: var(--primary); }

/* ---------- 逐层浮现（入场动画） ---------- */
.home-reveal { opacity: 0; transform: translateY(26px);
  animation: homeReveal .62s var(--bounce) forwards; }
.home-reveal.in { opacity: 1; transform: none; }
@keyframes homeReveal { from { opacity: 0; transform: translateY(26px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  .home-stage .aurora, .cd-banner .cd-orbit, .greet-dot { animation: none !important; }
  .home-reveal { opacity: 1; transform: none; }
}

/* ---------- 移动端适配 ---------- */
@media (max-width: 720px) {
  .main-panel { padding: 22px 18px 20px; }
  .main-title { font-size: 24px; }
  .greet-word { font-size: 27px; }
  .cd-banner .cd-n { font-size: 38px; }
  .home-cta { min-width: 0; width: 100%; }
  .quest-actions { flex-direction: column; }
  .home-path .path-node { min-width: 50px; }
}
'''
t += HOME_CSS
open(p, 'w', encoding='utf-8').write(t)
print('home css v2 appended, total len', len(t))
