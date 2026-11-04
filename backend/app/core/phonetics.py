# -*- coding: utf-8 -*-
"""英语音素（IPA）模块：44 音素表 + 音标拆分器。

44 个标准英语音素：20 元音（12 单元音 + 8 双元音）+ 24 辅音。
每个音素配权威例词（TTS 合成发音，听例词学音素——多邻国式教学法）。
"""
import re
from typing import Optional

# ipa -> 信息。type: 单元音/双元音/爆破音/摩擦音/破擦音/鼻音/边音/半元音
_PHONEMES: dict[str, dict] = {
    # ---------- 元音 20 ----------
    "iː": {"zh": "长音衣", "en": "long e", "type": "单元音", "word": "see", "phon": "siː"},
    "ɪ":  {"zh": "短音衣", "en": "short i", "type": "单元音", "word": "sit", "phon": "sɪt"},
    "e":  {"zh": "埃", "en": "e", "type": "单元音", "word": "bed", "phon": "bed"},
    "æ":  {"zh": "爱", "en": "a", "type": "单元音", "word": "cat", "phon": "kæt"},
    "ɑː": {"zh": "长啊", "en": "long a", "type": "单元音", "word": "father", "phon": "ˈfɑːðə"},
    "ɒ":  {"zh": "短哦", "en": "short o", "type": "单元音", "word": "hot", "phon": "hɒt"},
    "ɔː": {"zh": "长哦", "en": "long o", "type": "单元音", "word": "law", "phon": "lɔː"},
    "ʊ":  {"zh": "短乌", "en": "short u", "type": "单元音", "word": "put", "phon": "pʊt"},
    "uː": {"zh": "长乌", "en": "long u", "type": "单元音", "word": "food", "phon": "fuːd"},
    "ʌ":  {"zh": "阿", "en": "short u", "type": "单元音", "word": "cup", "phon": "kʌp"},
    "ɜː": {"zh": "儿", "en": "er", "type": "单元音", "word": "bird", "phon": "bɜːd"},
    "ə":  {"zh": "弱儿", "en": "schwa", "type": "单元音", "word": "about", "phon": "əˈbaʊt"},
    "eɪ": {"zh": "诶衣", "en": "ay", "type": "双元音", "word": "day", "phon": "deɪ"},
    "aɪ": {"zh": "爱衣", "en": "eye", "type": "双元音", "word": "my", "phon": "maɪ"},
    "ɔɪ": {"zh": "哦衣", "en": "oy", "type": "双元音", "word": "boy", "phon": "bɔɪ"},
    "aʊ": {"zh": "啊乌", "en": "ow", "type": "双元音", "word": "now", "phon": "naʊ"},
    "əʊ": {"zh": "欧", "en": "oh", "type": "双元音", "word": "go", "phon": "ɡəʊ"},
    "ɪə": {"zh": "衣儿", "en": "ear", "type": "双元音", "word": "ear", "phon": "ɪə"},
    "eə": {"zh": "爱儿", "en": "air", "type": "双元音", "word": "air", "phon": "eə"},
    "ʊə": {"zh": "乌儿", "en": "tour", "type": "双元音", "word": "tour", "phon": "tʊə"},
    # ---------- 辅音 24 ----------
    "p":  {"zh": "泼", "en": "p", "type": "清爆破音", "word": "pen", "phon": "pen"},
    "b":  {"zh": "波", "en": "b", "type": "浊爆破音", "word": "bad", "phon": "bæd"},
    "t":  {"zh": "特", "en": "t", "type": "清爆破音", "word": "tea", "phon": "tiː"},
    "d":  {"zh": "得", "en": "d", "type": "浊爆破音", "word": "did", "phon": "dɪd"},
    "k":  {"zh": "克", "en": "k", "type": "清爆破音", "word": "cat", "phon": "kæt"},
    "ɡ":  {"zh": "哥", "en": "g", "type": "浊爆破音", "word": "got", "phon": "ɡɒt"},
    "tʃ": {"zh": "吃", "en": "ch", "type": "清破擦音", "word": "chin", "phon": "tʃɪn"},
    "dʒ": {"zh": "之", "en": "j", "type": "浊破擦音", "word": "June", "phon": "dʒuːn"},
    "f":  {"zh": "夫", "en": "f", "type": "清摩擦音", "word": "fall", "phon": "fɔːl"},
    "v":  {"zh": "乌夫", "en": "v", "type": "浊摩擦音", "word": "voice", "phon": "vɔɪs"},
    "θ":  {"zh": "咬舌丝", "en": "th", "type": "清摩擦音", "word": "thin", "phon": "θɪn"},
    "ð":  {"zh": "咬舌日", "en": "th", "type": "浊摩擦音", "word": "then", "phon": "ðen"},
    "s":  {"zh": "丝", "en": "s", "type": "清摩擦音", "word": "so", "phon": "səʊ"},
    "z":  {"zh": "日丝", "en": "z", "type": "浊摩擦音", "word": "zoo", "phon": "zuː"},
    "ʃ":  {"zh": "嘘", "en": "sh", "type": "清摩擦音", "word": "ship", "phon": "ʃɪp"},
    "ʒ":  {"zh": "日", "en": "zh", "type": "浊摩擦音", "word": "vision", "phon": "ˈvɪʒn"},
    "h":  {"zh": "喝", "en": "h", "type": "清摩擦音", "word": "hot", "phon": "hɒt"},
    "m":  {"zh": "姆", "en": "m", "type": "鼻音", "word": "map", "phon": "mæp"},
    "n":  {"zh": "恩", "en": "n", "type": "鼻音", "word": "nice", "phon": "naɪs"},
    "ŋ":  {"zh": "昂", "en": "ng", "type": "鼻音", "word": "sing", "phon": "sɪŋ"},
    "l":  {"zh": "勒", "en": "l", "type": "边音", "word": "leg", "phon": "leɡ"},
    "r":  {"zh": "日儿", "en": "r", "type": "卷舌音", "word": "red", "phon": "red"},
    "j":  {"zh": "耶", "en": "y", "type": "半元音", "word": "yes", "phon": "jes"},
    "w":  {"zh": "乌", "en": "w", "type": "半元音", "word": "wet", "phon": "wet"},
}

# 多字符音素优先（双元音/长音 ɪə、tʃ 等）
_ORDERED = sorted(_PHONEMES.keys(), key=len, reverse=True)

_STRESS = re.compile(r"[ˈ'ˌ\s]")


def list_phonemes() -> dict:
    """按教学分组返回 44 音素。"""
    vowels = [{"ipa": k, **v} for k, v in _PHONEMES.items() if v["type"] in ("单元音", "双元音")]
    consonants = [{"ipa": k, **v} for k, v in _PHONEMES.items()
                  if v["type"] not in ("单元音", "双元音")]
    return {"total": len(_PHONEMES), "vowel_count": len(vowels),
            "consonant_count": len(consonants), "vowels": vowels, "consonants": consonants}


def parse_phonetic(phonetic: str) -> list[str]:
    """音标字符串 -> 音素序列（最长匹配，兼容 : 长音变体）。

    "əˈbɪlɪtɪ" -> [ə, b, ɪ, l, ɪ, t, ɪ]
    "i:"       -> [iː]（兼容 ASCII 冒号）
    """
    if not phonetic:
        return []
    s = _STRESS.sub("", phonetic)
    s = s.replace(":", "ː")  # ASCII 冒号 -> IPA 长音符号
    result: list[str] = []
    i = 0
    while i < len(s):
        matched = False
        for ph in _ORDERED:
            if s.startswith(ph, i):
                result.append(ph)
                i += len(ph)
                matched = True
                break
        if not matched:
            i += 1  # 无法识别的符号跳过
    return result


def phoneme_info(ipa: str) -> Optional[dict]:
    info = _PHONEMES.get(ipa)
    if info is None:
        return None
    return {"ipa": ipa, **info}


def word_phonemes(phonetic: str) -> list[dict]:
    """音标 -> 音素序列（前端逐音素点听例词）。
    "əˈbɪlɪtɪ" -> [{ipa:ə, zh:弱儿, type:单元音, example:about}, ...]
    """
    out = []
    for ph in parse_phonetic(phonetic or ""):
        info = _PHONEMES.get(ph)
        if info:
            out.append({"ipa": ph, "zh": info["zh"], "type": info["type"],
                        "example": info["word"]})
    return out
