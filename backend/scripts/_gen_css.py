# -*- coding: utf-8 -*-
import io

css = r'''/* ================= 带教模式 · 一屏一口全屏流（阶段一） ================= */
.coach-lock { overflow: hidden; }
.coach-root { position: fixed; inset: 0; z-index: 92; display: flex; flex-direction: column;
  background:
    radial-gradient(900px 420px at 85% -10%, rgba(232,168,56,.07), transparent 60%),
    radial-gradient(700px 400px at -10% 0%, rgba(127,178,217,.07), transparent 55%),
    var(--bg); }
.coach-top { display: flex; align-items: center; gap: 12px; padding: 12px 16px;
  border-bottom: 2px solid var(--border); background: rgba(10,14,20,.92); backdrop-filter: blur(12px); }
.coach-exit { min-height: 40px; padding: 0 14px; white-space: nowrap; font-size: 14px; }
.coach-exit svg { vertical-align: -2px; }
.coach-progress { flex: 1; display: flex; align-items: center; gap: 10px; min-width: 0; }
.cp-bar { flex: 1; height: 12px; border-radius: 99px; background: var(--panel-3);
  border: 2px solid var(--border); overflow: hidden; }
.cp-fill { height: 100%; border-radius: 99px;
  background: linear-gradient(90deg, var(--primary-deep), var(--accent));
  transition: width .4s var(--ease); }
.cp-text { font-family: var(--mono); font-size: 11.5px; font-weight: 800; color: var(--dim); white-space: nowrap; }
.coach-title { max-width: 28%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-size: 12px; color: var(--faint); font-weight: 700; }
.coach-body { flex: 1; overflow-y: auto; padding: 26px 18px 30px; }
.coach-inner { max-width: 620px; margin: 0 auto; }
.coach-card { animation: coachIn .4s var(--ease); }
@keyframes coachIn { from { opacity: 0; transform: translateY(16px) scale(.985); } to { opacity: 1; transform: none; } }
.coach-bottom { padding: 14px 18px; border-top: 2px solid var(--border); background: rgba(10,14,20,.92);
  display: flex; flex-direction: column; gap: 10px; }
.coach-bottom .btn { min-height: 54px; font-size: 16.5px; width: 100%; }
.coach-go { border-bottom-width: 4px !important; }
.coach-go:active { transform: translateY(2px); border-bottom-width: 2px !important; }
.coach-cta { background: linear-gradient(180deg, var(--accent-hi), var(--accent)) !important;
  border-color: var(--accent-edge) !important; color: #241a05 !important; }
.coach-retry { background: linear-gradient(180deg, var(--danger), #d84a4a) !important;
  border-color: var(--danger-edge) !important; }
.coach-cc { min-height: 42px; font-size: 13px; font-weight: 800; display: flex; align-items: center; gap: 8px;
  padding: 0 14px; border-radius: 12px; background: var(--panel-3); color: var(--dim); }
.coach-cc-sub { color: var(--faint); }

.coach-kick { margin-bottom: 14px; }
.coach-story { font-size: 16.5px; line-height: 1.85; font-weight: 600; margin: 14px 0; color: var(--text); }
.coach-have, .coach-will { display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px;
  border: 2px solid var(--border); border-radius: 14px; background: var(--panel-2); margin-top: 12px; }
.coach-have svg { color: var(--ok); margin-top: 3px; }
.coach-will svg { color: var(--accent); margin-top: 3px; }
.ch-lab { font-size: 11.5px; font-weight: 800; color: var(--dim); letter-spacing: .5px; }
.ch-txt { font-size: 15px; font-weight: 700; margin-top: 2px; line-height: 1.6; }
.coach-analogy { font-size: 16px; font-weight: 800; line-height: 1.8; margin: 8px 0 14px; }
.coach-skeleton { border: 2px solid var(--accent-edge); border-radius: 14px; padding: 14px 16px;
  background: rgba(232,168,56,.06); margin: 12px 0; }
.cs-lab { font-size: 11.5px; font-weight: 800; color: var(--accent); letter-spacing: .5px; margin-bottom: 6px; }
.cs-main { font-family: var(--mono); font-size: 15.5px; font-weight: 700; color: var(--accent-hi); line-height: 1.7; }
.coach-mn { margin-top: 12px; font-size: 13px; color: var(--gold, var(--accent)); font-weight: 800;
  display: flex; gap: 8px; align-items: center; }
.coach-sec { text-align: center; padding: 34px 10px; }
.cs-num { width: 72px; height: 72px; margin: 0 auto 18px; display: grid; place-items: center;
  font-family: var(--head); font-size: 34px; font-weight: 800; color: var(--accent);
  background: rgba(232,168,56,.08); border: 3px solid var(--accent-edge); border-radius: 22px;
  box-shadow: 0 5px 0 var(--accent-edge); }
.cs-title { font-family: var(--head); font-size: 24px; font-weight: 800; line-height: 1.4; }
.cs-sub { margin-top: 8px; font-size: 13.5px; color: var(--dim); font-weight: 700; }
.coach-rule { font-size: 16px; line-height: 1.95; font-weight: 600; padding: 6px 2px; }
.coach-ex { padding: 16px; border: 2px solid var(--border); border-radius: 14px; background: var(--panel-2); }
.ce-en { font-size: 18px; font-weight: 800; line-height: 1.6; color: var(--text); }
.ce-en b, .ce-en .hl { color: var(--accent-hi); }
.ce-cn { margin-top: 8px; font-size: 14.5px; color: var(--dim); line-height: 1.7; }
.ce-note { margin-top: 10px; font-size: 13px; color: var(--primary); font-weight: 700; display: flex; gap: 6px; }
.ce-listen { margin-top: 12px; min-height: 42px; }
.coach-q { font-family: var(--head); font-size: 18px; font-weight: 800; line-height: 1.65; margin-bottom: 4px; }
.coach-opts { display: flex; flex-direction: column; gap: 12px; margin-top: 16px; }
.coach-opt { min-height: 58px; font-size: 15.5px; font-weight: 800; }
.coach-opt .o-key { width: 32px; height: 32px; font-size: 15px; }
.coach-fb-zone { margin-top: 14px; }
.coach-fb-zone .fb-panel { animation: coachIn .3s var(--ease); }
.coach-cn { font-family: var(--head); font-size: 19px; font-weight: 800; line-height: 1.7; margin: 6px 0 14px; }
.coach-scaff { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; }
.coach-scaff .chip { min-height: 42px; font-size: 13.5px; font-weight: 800; padding: 0 16px; }
.coach-scaff-out { margin-bottom: 12px; }
.coach-scaff-panel { padding: 12px 14px; border: 2px solid var(--border); border-radius: 12px;
  background: var(--panel-2); font-size: 13.5px; line-height: 1.7; margin-bottom: 8px; color: var(--text); }
.coach-scaff-panel.dim-p { color: var(--dim); }
.coach-kw { font-family: var(--mono); font-size: 14px; font-weight: 800; color: var(--accent-hi); letter-spacing: 1px; }
.coach-produce-row { display: flex; gap: 10px; }
.coach-produce-row .input { flex: 1; min-height: 50px; font-size: 15.5px; }
.coach-produce-row .btn { min-height: 50px; white-space: nowrap; }
.coach-hear { min-height: 44px; margin-top: 10px; width: 100%; }
.coach-wrap { text-align: center; padding: 10px 4px; }
.coach-stars { display: flex; justify-content: center; gap: 14px; margin-bottom: 14px; }
.coach-stars .star { font-size: 44px; color: var(--panel-3); transition: color .3s var(--ease), transform .3s var(--bounce); }
.coach-stars .star.on { color: var(--accent); transform: scale(1.12); }
.cw-title { font-family: var(--head); font-size: 21px; font-weight: 800; line-height: 1.5; }
.cw-stats { margin-top: 6px; font-size: 13px; color: var(--dim); font-weight: 700; }
.coach-summary { margin-top: 18px; text-align: left; white-space: pre-wrap; font-size: 14px; line-height: 1.9;
  padding: 14px 16px; border: 2px solid var(--border); border-radius: 14px; background: var(--panel-2); }
.coach-review { margin-top: 10px; font-size: 12.5px; color: var(--dim); font-weight: 700; text-align: left; }
.coach-wrap .tc-mastery { justify-content: center; }
@media (max-width: 560px) {
  .coach-title { display: none; }
  .cp-text { font-size: 10.5px; }
  .coach-top { gap: 8px; padding: 10px 12px; }
}
'''
io.open(r"scripts\_coach_style.css", "w", encoding="utf-8", newline="\n").write(css)
print("css written", len(css))
