# -*- coding: utf-8 -*-
"""发音 API：音色列表 / 合成音频 / 录音评分。"""
import tempfile
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..core.speech import (DEFAULT_RATE, DEFAULT_VOICE, SLOW_RATE, VOICES,
                           score_pronunciation, tts_cache, warm_texts)

router = APIRouter(prefix="/api/speech", tags=["speech"])


def _check_word(word: str):
    if not word or len(word) > 80:
        raise HTTPException(400, "单词长度必须在 1-80 个字符之间")


def _check_voice(voice: str):
    if voice not in VOICES:
        raise HTTPException(400, f"未知音色: {voice}")


def _check_rate(rate: str):
    import re
    if not re.fullmatch(r"[+-]\d{1,3}%", rate):
        raise HTTPException(400, f"非法语速: {rate}（格式 ±NN%）")


@router.get("/voices")
def voices():
    return {"default": DEFAULT_VOICE, "default_rate": DEFAULT_RATE,
            "slow_rate": SLOW_RATE, "voices": VOICES}


@router.get("/audio")
def tts_audio(word: str, voice: str = DEFAULT_VOICE, rate: str = DEFAULT_RATE):
    """合成单词发音（缓存），直接返回 mp3。rate 支持慢速（如 -30%）。"""
    _check_voice(voice)
    _check_rate(rate)
    _check_word(word)
    try:
        path = tts_cache.get(word, voice, rate)
    except Exception as e:
        raise HTTPException(502, f"TTS 合成失败: {e}")
    return FileResponse(path, media_type="audio/mpeg")


class TtsBody(BaseModel):
    word: str
    voice: str = DEFAULT_VOICE
    rate: str = DEFAULT_RATE


class WarmBody(BaseModel):
    texts: list[str] = []


@router.post("/warm")
def warm(body: WarmBody):
    """后台预合成一批文本发音（页面加载时调用，点听零延迟）。"""
    return warm_texts(body.texts)


@router.post("/tts")
def tts(body: TtsBody):
    _check_voice(body.voice)
    _check_rate(body.rate)
    _check_word(body.word)
    try:
        path = tts_cache.get(body.word, body.voice, body.rate)
    except Exception as e:
        raise HTTPException(502, f"TTS 合成失败: {e}")
    return {"word": body.word, "voice": body.voice, "rate": body.rate,
            "audio": f"/api/speech/audio?word={body.word}&voice={body.voice}&rate={body.rate}"}


@router.post("/score")
def score_audio(request: Request, word: str = Form(""), text: str = Form(""),
                voice: str = Form(DEFAULT_VOICE), file: UploadFile = File(...)):
    """上传录音（wav/mp3/m4a）→ MFCC 特征对比参考音频 → 0-100 分。
    word: 单词评分；text: 句子跟读评分（整句 TTS 合成参考音）。
    """
    if voice not in VOICES:
        raise HTTPException(400, f"未知音色: {voice}")
    if not (word.strip() or text.strip()):
        raise HTTPException(400, "word 或 text 至少提供一个")
    from ..core.upload_guard import read_stream_limited
    if len(word) > 80 or len(text) > 500:
        raise HTTPException(400, "word 最多 80 字符，text 最多 500 字符")
    suffix = Path(file.filename or "upload.wav").suffix or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(read_stream_limited(file.file, 15 * 1024 * 1024))
        tmp_path = tmp.name
    try:
        result = score_pronunciation(tmp_path, word, text, voice)
        result["word"] = word
        result["text"] = text
        result["voice"] = voice
        # 发音挑战落库（量化通关数据源：L1 音标地基）
        try:
            db = request.app.state.db
            if db is not None:
                db.record_speak_attempt()
        except Exception:
            # 发音次数统计失败会拖累 path L1 通关数据 → 必须留痕
            logger.warning("发音评分次数统计失败", exc_info=True)
        return result
    except Exception as e:
        raise HTTPException(422, f"评分失败: {e}")
    finally:
        try:
            Path(tmp_path).unlink()
        except OSError:  # 临时录音文件清理尽力而为, 失败无害
            pass
