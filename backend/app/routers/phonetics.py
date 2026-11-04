# -*- coding: utf-8 -*-
"""音素（元音/辅音）API + 发音跟读。"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..core.phonetics import list_phonemes, phoneme_info
from ..core.speech import DEFAULT_VOICE, VOICES, tts_cache

router = APIRouter(prefix="/api/phonetics", tags=["phonetics"])


@router.get("")
def phonemes():
    """44 音素：20 元音（12 单元音+8 双元音）+ 24 辅音，含例词。"""
    return list_phonemes()


@router.get("/audio")
def phoneme_audio(ipa: str, voice: str = DEFAULT_VOICE):
    """音素例词发音（TTS 缓存）。如 /æ/ -> cat。"""
    if voice not in VOICES:
        raise HTTPException(400, f"未知音色: {voice}")
    info = phoneme_info(ipa)
    if info is None:
        raise HTTPException(404, f"未知音素: {ipa}")
    try:
        path = tts_cache.get(info["word"], voice)
    except Exception as e:
        raise HTTPException(502, f"TTS 合成失败: {e}")
    return FileResponse(path, media_type="audio/mpeg")
