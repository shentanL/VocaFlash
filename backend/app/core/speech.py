# -*- coding: utf-8 -*-
"""发音模块：edge-tts 合成参考音频 + MFCC 特征相似度评分。

评分原理（真实音频特征，可量化验证）:
- 用户录音与参考音频分别提取 13 维 MFCC 序列
- DTW 对齐求最小累积距离（容忍语速差异）
- 归一化映射到 0-100 分，附带时长/音量等可解释指标
"""
import asyncio
import hashlib
import logging
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import numpy as np

logger = logging.getLogger(__name__)

AUDIO_CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "audio_cache"

DEFAULT_VOICE = "en-US-JennyNeural"
VOICES = {
    "en-US-JennyNeural": "美音·女声",
    "en-US-GuyNeural": "美音·男声",
    "en-GB-SoniaNeural": "英音·女声",
    "en-GB-RyanNeural": "英音·男声",
}
DEFAULT_RATE = "+0%"
SLOW_RATE = "-30%"  # 慢速跟读（多邻国式：听不清就放慢）


def _clean_word(word: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9-]", "_", word.strip().lower())
    return s[:80]  # 整句文件名截断，防超长


# ---------- TTS ----------

def _normalize_loudness(path: str) -> None:
    """统一音量：两遍法按 RMS 归一化到 -20 dB（短单词比 EBU loudnorm 更稳，音量一致）。"""
    import re as _re
    tmp = path + ".nrm.mp3"
    try:
        r = subprocess.run(
            ["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, timeout=30, text=True)
        m = _re.search(r"mean_volume:\s*([-\d.]+) dB", r.stderr or "")
        if not m:
            return
        gain = -20.0 - float(m.group(1))
        subprocess.run(
            ["ffmpeg", "-y", "-i", path,
             "-af", f"volume={gain:.2f}dB,alimiter=limit=0.95",
             "-ar", "44100", "-b:a", "128k", tmp],
            capture_output=True, timeout=30, check=True)
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:  # 清理尽力而为, 失败无害
            pass


async def _edge_synth(word: str, voice: str, rate: str, out_path: str):
    import edge_tts
    comm = edge_tts.Communicate(word, voice, rate=rate)
    await comm.save(out_path)
    _normalize_loudness(out_path)  # 统一音量，保证所有音频音量一致


class TtsCache:
    """按 词+音色+语速 缓存合成音频，同配置只合成一次。"""

    def __init__(self, dir: Optional[Path] = None,
                 synth_fn: Optional[Callable[[str, str, str, str], None]] = None):
        self.dir = dir or AUDIO_CACHE_DIR
        self.dir.mkdir(parents=True, exist_ok=True)
        # 防御：清扫历史 0 字节空缓存（edge-tts 空流会静默生成空文件，污染缓存）
        for _f in self.dir.glob("*.mp3"):
            try:
                if _f.stat().st_size == 0:
                    _f.unlink(missing_ok=True)
            except OSError:  # 清理尽力而为, 失败无害
                pass
        self._synth = synth_fn or self._default_synth
        self._lock = threading.Lock()  # 防并发请求同时合成同一词双写文件
        self.max_bytes = 500 * 1024 * 1024  # D-03：缓存总量上限 500MB
        self._last_evict = 0.0
        self._evicting = False

    def _default_synth(self, word: str, voice: str, rate: str, out_path: str):
        asyncio.run(_edge_synth(word, voice, rate, out_path))

    def get(self, word: str, voice: str = DEFAULT_VOICE, rate: str = DEFAULT_RATE) -> str:
        key = hashlib.md5(f"{word}|{voice}|{rate}".encode()).hexdigest()[:12]
        path = self.dir / f"{key}_{_clean_word(word)}.mp3"
        # 防御：历史残留的 0 字节空文件一律视为未命中（edge-tts 失败会静默留空文件）
        if path.exists() and path.stat().st_size == 0:
            try:
                path.unlink()
            except OSError:  # 清理尽力而为, 失败无害
                pass
        need_evict = False
        if not path.exists():
            # 加锁：两个并发请求命中同一未缓存词时避免重复合成/半成品文件
            with self._lock:
                if not path.exists() or path.stat().st_size == 0:
                    if path.exists():
                        try:
                            path.unlink()
                        except OSError:  # 清理尽力而为, 失败无害
                            pass
                    # edge-tts 在线合成：瞬时抖动自动重试 2 次（间隔 0.8s），稳定后自愈
                    last_exc = None
                    for _attempt in range(3):
                        try:
                            self._synth(word, voice, rate, str(path))
                            break
                        except Exception as _e:
                            last_exc = _e
                            try:
                                if path.exists() and path.stat().st_size == 0:
                                    path.unlink()
                            except OSError:  # 清理尽力而为, 失败无害
                                pass
                            time.sleep(0.8)
                    else:
                        # 重试仍失败：清掉残留空/半成品文件，报错走前端本地语音兜底
                        try:
                            if path.exists() and path.stat().st_size == 0:
                                path.unlink()
                        except OSError:  # 清理尽力而为, 失败无害
                            pass
                        raise last_exc
                    # 防御：0 字节合成结果视为失败，删除并报错，避免空文件污染缓存
                    if path.exists() and path.stat().st_size == 0:
                        path.unlink(missing_ok=True)
                        raise RuntimeError(f"TTS 合成结果为空: {word}")
                    need_evict = True
        # 缓存命中必须零额外磁盘扫描；只有新合成文件才在后台节流淘汰
        if need_evict:
            now = time.monotonic()
            if now - self._last_evict > 300 and not self._evicting:
                self._last_evict = now
                self._evicting = True
                def _bg():
                    try: self._evict_if_needed()
                    finally: self._evicting = False
                threading.Thread(target=_bg, daemon=True).start()
        return str(path)

    def _evict_if_needed(self) -> None:
        """D-03：缓存超过上限时按最近访问时间淘汰最旧文件。"""
        try:
            files = []
            total = 0
            for ent in os.scandir(self.dir):
                if ent.name.endswith(".mp3") and ent.is_file():
                    st = ent.stat()
                    files.append((st.st_atime, ent.path, st.st_size))
                    total += st.st_size
            if total <= self.max_bytes:
                return
            files.sort(key=lambda x: x[0])
            with self._lock:
                for _at, fp, sz in files:
                    if total <= self.max_bytes * 0.8:
                        break
                    try:
                        os.unlink(fp)
                        total -= sz
                    except OSError:
                        pass
        except Exception:
            pass


tts_cache = TtsCache()

# ---------- 预热（页面加载即后台合成，点听零延迟） ----------
_WARM_SEM = threading.BoundedSemaphore(2)   # 并发上限 2，避免抢机器


def warm_texts(texts: list[str]) -> dict:
    """后台预合成一批文本发音（已缓存/空文本跳过；不阻塞响应）。"""
    todo = []
    for t in texts:
        t = (t or "").strip()
        if not t:
            continue
        key = hashlib.md5(f"{t}|{DEFAULT_VOICE}|{DEFAULT_RATE}".encode()).hexdigest()[:12]
        p = AUDIO_CACHE_DIR / f"{key}_{_clean_word(t)}.mp3"
        if not p.exists() or p.stat().st_size == 0:
            todo.append(t)
        if len(todo) >= 60:
            break
    if not todo:
        return {"pending": 0, "status": "cached"}

    def _worker():
        for t in todo:
            try:
                with _WARM_SEM:
                    tts_cache.get(t)
            except Exception:
                # 预热失败无害: 首次请求现合成即可
                logger.debug("TTS 预热失败", exc_info=True)

    threading.Thread(target=_worker, daemon=True).start()
    return {"pending": len(todo), "status": "warming"}


# ---------- 发音评分 ----------

def _load_audio(path: str, sr: int = 16000) -> np.ndarray:
    import librosa
    y, _ = librosa.load(path, sr=sr, mono=True)
    if len(y) == 0:
        raise ValueError("音频为空")
    return y


def _mfcc(y: np.ndarray, sr: int = 16000) -> np.ndarray:
    import librosa
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, n_fft=2048, hop_length=512)
    # 丢弃能量维 c0（数值远大于音色系数，会淹没相似度），保留 c1-c12 音色形状
    mfcc = mfcc[1:, :]
    # 逐帧归一化（去除响度影响，保留音色形状）
    norm = np.linalg.norm(mfcc, axis=0, keepdims=True) + 1e-8
    return mfcc / norm


def _dtw_cost(a: np.ndarray, b: np.ndarray) -> float:
    import librosa
    # librosa 约定 X shape=(K, N)：K=特征维, N=帧数（内部会转置），不要手动 .T
    D, _ = librosa.sequence.dtw(X=a, Y=b, metric="sqeuclidean")
    return float(D[-1, -1])


def score_from_audio(user_audio: str, ref_audio: str) -> dict:
    """纯算法评分：用户音频 vs 参考音频。返回 0-100 分 + 可解释指标。"""
    import librosa
    y_user, _ = librosa.load(user_audio, sr=16000, mono=True)
    y_ref, _ = librosa.load(ref_audio, sr=16000, mono=True)
    # 去首尾静音（TTS 音频带 padding / 用户录音带环境音），避免静音帧噪声
    y_user, _ = librosa.effects.trim(y_user, top_db=30)
    y_ref, _ = librosa.effects.trim(y_ref, top_db=30)
    if len(y_user) == 0 or len(y_ref) == 0:
        raise ValueError("音频为空，无法评分")

    mfcc_user = _mfcc(y_user)
    mfcc_ref = _mfcc(y_ref)

    # 对齐长度后先算逐帧余弦相似度均值（快速粗略分）
    n = min(mfcc_user.shape[1], mfcc_ref.shape[1])
    if n < 5:
        raise ValueError("音频过短，无法评分")
    cos_sim = float(np.mean(np.sum(mfcc_user[:, :n] * mfcc_ref[:, :n], axis=0)))

    # DTW 全局对齐距离（容忍语速差异）
    dtw_cost = _dtw_cost(mfcc_user, mfcc_ref)
    norm_cost = dtw_cost / (mfcc_user.shape[1] + mfcc_ref.shape[1])
    # 余弦相似度（音色形状）+ DTW 距离（语速节奏），加权融合
    score = round(100.0 * (0.6 * max(0.0, cos_sim) + 0.4 * float(np.exp(-norm_cost * 2.0))), 1)

    duration_user = len(y_user) / 16000
    duration_ref = len(y_ref) / 16000

    if score >= 85:
        feedback = "发音很标准，继续保持！"
        mic_level = 5
    elif score >= 75:
        feedback = "非常好，发音接近标准！"
        mic_level = 4
    elif score >= 60:
        feedback = "整体不错，注意个别音素再练练。"
        mic_level = 3
    elif score >= 40:
        feedback = "发音有差距，建议先听标准发音再跟读。"
        mic_level = 2
    else:
        feedback = "发音偏差较大，放慢速度逐词模仿。"
        mic_level = 1

    return {
        "score": score,
        "mic_level": mic_level,
        "feedback": feedback,
        "duration_s": round(duration_user, 2),
        "ref_duration_s": round(duration_ref, 2),
        "mfcc_distance": round(dtw_cost, 2),
        "cosine_similarity": round(cos_sim, 4),
    }


def score_pronunciation(user_audio: str, word: str = "", text: str = "", voice: str = DEFAULT_VOICE) -> dict:
    """完整评分流程：合成参考音频（常速）→ 特征对比。
    word: 单词评分；text: 句子跟读评分（整句 TTS 合成参考音）。
    """
    ref_text = text.strip() if text.strip() else word.strip()
    if not ref_text:
        raise ValueError("word/text 不能为空")
    ref = tts_cache.get(ref_text, voice)
    return score_from_audio(user_audio, ref)
