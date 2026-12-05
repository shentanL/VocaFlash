import pathlib

p = pathlib.Path('frontend/assets/ability.js')
s = p.read_text(encoding='utf-8')

s = s.replace('''  let state = { dim: null, items: [], idx: 0, score: 0, answered: 0 };''',
'''  let state = { dim: null, mode: "", items: [], idx: 0, score: 0, answered: 0 };
  const MODES = {
    meaning: [["", "基础释义"], ["polysemy", "一词多义"], ["pos", "词性判断"], ["synonym", "近义辨析"]],
    recall: [["", "中译英"], ["word_form", "词形变化"]],
    spelling: [["", "听音写词"]],
    context: [["", "例句语境"], ["cloze", "真题完形"]],
  };''')

s = s.replace('''      + '<div class="chips mt10" id="dimBtns"></div>'
      + '<div id="trainBox" class="mt14"></div></section>' ''',
'''      + '<div class="chips mt10" id="dimBtns"></div>'
      + '<div class="chips mt8" id="modeBtns"></div>'
      + '<div id="trainBox" class="mt14"></div></section>' ''')

s = s.replace('''  function renderTrain() {''',
'''  function renderModes(dim) {
    const modes = MODES[dim] || [["", "默认"]];
    state.mode = modes[0][0];
    $("modeBtns").innerHTML = modes.map((m) =>
      '<button class="chip mode-btn' + (m[0] === state.mode ? " on" : "") + '" data-mode="' + m[0] + '">'
      + esc(m[1]) + "</button>").join("");
    $("modeBtns").querySelectorAll(".mode-btn").forEach((b) => {
      b.onclick = () => {
        state.mode = b.dataset.mode;
        $("modeBtns").querySelectorAll(".mode-btn").forEach((x) => x.classList.toggle("on", x === b));
        startTrain(state.dim, state.mode);
      };
    });
  }

  function renderTrain() {''')

s = s.replace('''          const r = await apiPost("/api/ability/answer", {
            dim: state.dim, word_id: it.word_id, response: b.dataset.k, seed: it.seed,
          });''',
'''          const r = await apiPost("/api/ability/answer", {
            dim: state.dim, word_id: it.word_id, response: b.dataset.k, seed: it.seed,
            mode: it.qmode || state.mode, qid: it.qid || "",
          });''')

s = s.replace('''        const r = await apiPost("/api/ability/answer", {
          dim: state.dim, word_id: it.word_id, response: v, seed: it.seed,
        });''',
'''        const r = await apiPost("/api/ability/answer", {
          dim: state.dim, word_id: it.word_id, response: v, seed: it.seed,
          mode: it.qmode || state.mode, qid: it.qid || "",
        });''')

s = s.replace('''        $("fb").innerHTML = ok ? '<span class="pill green">拼对了</span>'
          : '<span class="pill red">正确拼写：' + esc(r.expected) + "</span>";''',
'''        $("fb").innerHTML = ok ? '<span class="pill green">拼对了</span>'
          : '<span class="pill red">正确答案：' + esc(r.expected) + "</span>";''')

s = s.replace('''      $("againBtn").onclick = () => startTrain(state.dim);''',
'''      $("againBtn").onclick = () => startTrain(state.dim, state.mode);''')

s = s.replace('''  async function startTrain(dim) {
    state.dim = dim;
    const r = await apiPost("/api/ability/train", { dim, limit: 10 });''',
'''  async function startTrain(dim, mode) {
    state.dim = dim;
    state.mode = mode || "";
    const r = await apiPost("/api/ability/train", { dim, limit: 10, mode: state.mode });''')

s = s.replace('''      $("trainBox").innerHTML = '<div class="fs12 faint">没有可用题目（先学几个词再来）。</div>';''',
'''      $("trainBox").innerHTML = '<div class="fs12 faint">没有可用题目（先学几个词，或换个训练模式）。</div>';''')

p.write_text(s, encoding='utf-8')
print('ability.js modes added')
