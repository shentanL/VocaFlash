# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()

# 1) 打卡点击：改为弹窗 + 原地重渲染
old = '''  document.addEventListener('click', async (e) => {
    const diag = e.target.closest('#diagBtn');
    if (diag) { store.set('coach_intro', '1'); Path.runDiagnostic(() => location.reload()); return; }
    const qd = e.target.closest('#questDone');
    if (qd) { const sts = await Path.stages(); Path.completeQuest(sts); location.reload(); return; }
  });'''
new = '''  document.addEventListener('click', async (e) => {
    const diag = e.target.closest('#diagBtn');
    if (diag) { store.set('coach_intro', '1'); Path.runDiagnostic(() => location.reload()); return; }
    const qd = e.target.closest('#questDone');
    if (qd) {
      const sts = await Path.stages();
      const res = await Path.completeQuest(sts);
      // 不刷新页面：弹窗反馈，关闭后原地重渲染
      showQuestModal(res, () => reloadHome());
      return;
    }
  });

  /* 打卡结果弹窗（成功/升段/未达标/已打过） */
  function showQuestModal(res, onClose) {
    const ok = res && res.ok;
    const ic = ok ? (res.type === 'levelup' || res.type === 'top' ? 'award' : 'check') : 'alert';
    const cls = ok ? 'ok' : 'warn';
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = '<div class="modal quest-modal">'
      + '<div class="qm-icon ' + cls + '">' + icon(ic, 30) + '</div>'
      + '<div class="qm-title">' + esc(res.title || '') + '</div>'
      + '<div class="qm-desc">' + esc(res.desc || '') + '</div>'
      + '<button class="btn btn-primary btn-block" id="qmOk">' + (ok ? '太好了' : '知道了') + '</button>'
      + '</div>';
    document.body.appendChild(mask);
    mask.onclick = (ev) => { if (ev.target === mask) { close(); } };
    mask.querySelector('#qmOk').onclick = () => { close(); };
    function close() {
      mask.remove();
      sfx.play('tap');
      onClose && onClose();
    }
  }

  /* 原地重渲染首页（不刷新页面） */
  function reloadHome() {
    app.innerHTML = skeletonCards(4, 110);
    Promise.all([
      apiGet('/api/stats/overview').catch(() => null),
      apiGet('/api/stats/due').catch(() => null),
      apiGet('/api/exam-countdown').catch(() => null),
      apiGet('/api/path/stages').catch(() => null),
      apiGet('/api/path/status').catch(() => null),
    ]).then((rs) => {
      renderAll(rs[0], rs[1], rs[2], rs[3], rs[4]);
    });
  }'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('index modal + reloadHome added')
