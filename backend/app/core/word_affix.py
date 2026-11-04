# -*- coding: utf-8 -*-
"""词根词缀分析器 + 派生词推荐（借鉴「不背单词」的词根词缀模块）。

规则式：命中常见前后缀就拆解，给出「前缀 + 词根 + 后缀」三段式拆解与释义。
派生词：在三大主词库中找同根派生（happy -> happiness/unhappy/happily）。
"""
import json
import logging

logger = logging.getLogger(__name__)
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
_lock = threading.Lock()
_cache = {}

# 前缀表：前缀 -> (含义, 优先级)。优先级越高越先尝试（长的先匹配）
PREFIXES = [
    ("anti", "反对，对抗", 3), ("auto", "自动", 3), ("circum", "周围，环绕", 3),
    ("contra", "相反，反对", 3), ("counter", "相反", 3), ("extra", "超出", 3),
    ("hyper", "超出，过度", 3), ("hypo", "在下，不足", 3), ("inter", "之间，相互", 3),
    ("intro", "向内，入内", 3), ("macro", "宏大", 3), ("micro", "微小", 3),
    ("mono", "单一", 3), ("multi", "多", 3), ("neo", "新", 3),
    ("over", "过度，在上", 3), ("para", "旁边，平行", 3), ("per", "贯穿，完全", 3),
    ("poly", "多", 3), ("pre", "预先，在前", 3), ("pro", "向前，支持", 3),
    ("pseudo", "假，伪", 3), ("re", "再，重新", 3), ("retro", "向后，回", 3),
    ("semi", "半", 3), ("sub", "在下，次级", 3), ("super", "超级，在上", 3),
    ("sur", "在上，超越", 2), ("syn", "共同，同时", 3), ("sym", "共同，同时", 3),
    ("tele", "远", 3), ("trans", "跨越，转变", 3), ("tri", "三", 2),
    ("ultra", "超，极端", 3), ("under", "不足，在下", 3), ("uni", "单一", 3),
    ("mal", "坏，恶", 2),
    ("de", "向下，去除", 2), ("en", "使，进入", 2), ("ad", "向，去", 2),
    ("be", "使，成为", 2), ("se", "分开", 2), ("ob", "反对，朝向", 2),
    ("com", "共同", 2), ("con", "共同", 2), ("col", "共同", 2), ("cor", "共同", 2),
    ("mis", "错误", 2), ("dis", "不，相反", 2), ("non", "非", 2),
    ("un", "不，相反", 2), ("in", "不，向内", 2), ("im", "不，向内", 2),
    ("il", "不", 2), ("ir", "不", 2), ("bi", "二", 2), ("co", "共同", 2),
    ("ex", "前任，向外", 2), ("fore", "前", 2), ("post", "后", 2),
    ("self", "自己", 2), ("out", "超过，向外", 2), ("up", "向上", 2),
    ("down", "向下", 2), ("mid", "中间", 1),
]
SUFFIXES = [
    ("isation", "名词（…化）", 3), ("ization", "名词（…化）", 3),
    ("tion", "名词（行为/状态）", 2), ("sion", "名词（行为/状态）", 2),
    ("ness", "名词（性质）", 2), ("ment", "名词（行为/结果）", 2),
    ("ance", "名词（性质）", 2), ("ence", "名词（性质）", 2),
    ("ity", "名词（性质）", 2), ("ship", "名词（关系/身份）", 2),
    ("hood", "名词（时期/状态）", 2), ("dom", "名词（领域）", 2),
    ("ism", "名词（主义）", 2), ("ist", "名词（人）", 2),
    ("age", "名词（集合/费用）", 2), ("ure", "名词（行为/结果）", 2),
    ("er", "名词（人/物）", 1), ("or", "名词（人/物）", 1),
    ("ful", "形容词（充满）", 2), ("less", "形容词（无）", 2),
    ("ous", "形容词（多）", 2), ("ive", "形容词（…的）", 2),
    ("able", "形容词（可…）", 2), ("ible", "形容词（可…）", 2),
    ("al", "形容词（…的）", 1), ("ic", "形容词（…的）", 1),
    ("y", "形容词（多…）", 1), ("ly", "副词（…地）", 2),
    ("ize", "动词（使…）", 2), ("ise", "动词（使…）", 2),
    ("en", "动词（使…）/形容词", 1), ("fy", "动词（使…）", 2),
    ("ate", "动词（使…）", 1), ("ing", "分词/名词", 1),
    ("ed", "过去式/分词", 1), ("ish", "形容词（有点…）", 1),
    ("ology", "名词（…学）", 3), ("graphy", "名词（…法/学）", 3),
    ("meter", "名词（测量…）", 2), ("cide", "名词（杀…者/行为）", 3),
    ("crat", "名词（统治者）", 3), ("archy", "名词（统治）", 3),
    ("phobia", "名词（恐惧症）", 3), ("phile", "名词（爱好者）", 3),
    ("itis", "名词（炎症）", 3), ("osis", "名词（状态）", 2),
    ("tude", "名词（状态）", 2), ("some", "形容词（…的）", 2),
    ("ward", "副词/形容词（向…）", 2), ("wise", "副词（…方向/方式）", 2),
    ("fold", "形容词/副词（…倍）", 2), ("proof", "形容词（防…）", 2),
    ("like", "形容词（像…）", 2), ("most", "形容词（最…）", 1),
]
MIN_ROOT = 3  # 词根最短长度，避免误拆
# 强后缀：语义明确、基本可确定是派生词（弱后缀需词根成词才保留）
STRONG_SUFFIXES = {
    "ation", "isation", "ization", "tion", "sion", "ness", "ment", "ance",
    "ence", "ity", "ship", "hood", "dom", "ism", "ist", "ful", "less",
    "ous", "ive", "able", "ible", "ize", "ise",
}

# 常见词根释义（刘晓燕式：词根意思记住，一个词根串起一串词）
ROOT_MEANINGS = {
    "spect": "看", "spic": "看", "dict": "说", "doc": "教/证明", "port": "拿，运",
    "cede": "走", "ceed": "走", "cess": "走", "scrib": "写", "script": "写",
    "graph": "写，画", "gram": "写，画", "duct": "引导", "duce": "引导",
    "mit": "送", "miss": "送", "fer": "带，拿", "struct": "建造", "form": "形状，形成",
    "tract": "拉，拖", "press": "压", "vis": "看", "vid": "看", "aud": "听",
    "tele": "远", "phon": "声音", "bio": "生命", "geo": "地球，土地", "therm": "热",
    "photo": "光", "chron": "时间", "path": "感情，病", "psych": "心理",
    "gen": "产生", "viv": "活", "voc": "声音，叫", "claim": "喊，叫", "clud": "关闭",
    "pose": "放", "pend": "挂，悬", "sist": "站", "stand": "站", "ven": "来",
    "vent": "来", "cept": "拿，取", "ceive": "拿，取", "tain": "握，持", "ten": "握，持",
    "tend": "伸，倾向", "tens": "伸，紧张", "bound": "边界，限制", "junct": "连接",
    "join": "连接", "lect": "选，读", "leg": "法，读", "liter": "文字", "man": "手",
    "mani": "手", "mob": "移动", "mot": "移动", "mov": "移动", "nov": "新",
    "oper": "工作", "opt": "选择", "pac": "和平", "pass": "通过，感情", "pat": "走，父",
    "ped": "脚", "pel": "推，驱", "puls": "推，驱", "pet": "追求，请求", "plen": "满",
    "plet": "满", "plic": "折叠，重叠", "popul": "人民", "publ": "人民", "quer": "寻求，问",
    "quest": "寻求，问", "quir": "寻求，问", "radi": "光线，辐射", "rupt": "断裂",
    "sacr": "神圣", "sci": "知道", "scope": "看，观察", "sec": "切，分", "sect": "切，分",
    "sent": "感觉", "sens": "感觉", "sequ": "跟随", "secut": "跟随", "serv": "保存，服务",
    "sign": "标记", "sol": "单独，太阳", "solu": "解开，解决", "son": "声音",
    "soph": "智慧", "spec": "看", "spir": "呼吸，精神", "st": "站", "stat": "站，立",
    "sti": "站", "stitut": "建立", "tain": "握", "tempor": "时间", "test": "见证，证明",
    "text": "编织，文字", "tort": "扭曲", "turb": "搅动，扰乱", "uni": "一", "ur": "城市",
    "vac": "空", "vacu": "空", "vad": "走，去", "vas": "走，去", "val": "价值，强壮",
    "ver": "真实", "verb": "词语", "vert": "转", "vers": "转", "via": "道路",
    "vict": "征服，胜利", "vinc": "征服，胜利", "vit": "生命", "vol": "意愿，飞",
    "volv": "滚，卷", "vor": "吃", "ward": "方向", "wis": "知道，智慧", "wit": "知道，智慧",
    "zo": "动物",
    # ---- 扩充词根（刘晓艳式：一个词根串起一串词） ----
    "ann": "年", "enn": "年", "annu": "年",
    "bell": "战争", "brev": "短", "cad": "落下", "cas": "落下", "cid": "切，落下",
    "circ": "环，圆", "cit": "唤起，呼叫", "cord": "心", "corp": "身体，团体",
    "cred": "相信", "cur": "跑，关心", "curs": "跑", "dem": "人民", "dent": "牙",
    "equ": "平等，相等", "fac": "做，制作", "fact": "做，制作", "fict": "做，制作",
    "fin": "结束，界限", "firm": "坚固", "fix": "固定", "flu": "流动", "flux": "流动",
    "grad": "步，级", "grat": "感激，高兴", "gress": "走，前进", "her": "粘，继承",
    "hydr": "水", "ject": "投掷", "labor": "劳动，工作", "lat": "拿，带",
    "liber": "自由", "lingu": "语言", "liter": "文字", "loc": "地方", "log": "说，学科",
    "loqu": "说", "lumin": "光", "magn": "大", "medi": "中间", "memor": "记忆",
    "merc": "商业，交易", "migr": "迁移", "min": "小，突出", "mir": "惊奇，看",
    "mod": "方式，尺度", "mon": "提醒，警告", "monstr": "显示", "mor": "死，习惯",
    "mort": "死", "nat": "出生，天生", "nav": "船", "neg": "否定", "nom": "名字，法则",
    "nomin": "名字", "norm": "规则，标准", "not": "知道，标记", "nounce": "宣布",
    "numer": "数字", "ord": "顺序，命令", "ori": "升起，开始", "par": "相等，准备",
    "part": "部分，分开", "pater": "父", "pati": "忍受，感情", "pen": "惩罚",
    "pend": "悬挂，花费", "peri": "周围，附近", "phil": "爱", "phob": "恐惧",
    "plor": "哭喊", "ploy": "折叠，使用", "pon": "放，置", "poss": "能，能力",
    "pot": "能力，权力", "preci": "价值，价格", "prim": "第一，最初", "pris": "拿，抓住",
    "priv": "私人，单独", "punct": "点，刺", "put": "思考，计算", "quire": "寻求，问",
    "reg": "统治，管理", "rect": "直，正确", "rid": "笑", "riv": "河，岸", "rot": "轮，旋转",
    "rud": "原始，粗野", "sal": "盐", "san": "健康", "sat": "满足，足够",
    "sed": "坐", "sen": "老，年长", "sid": "坐", "simil": "相同，相似",
    "soci": "同伴，社会", "sper": "希望", "strain": "拉紧", "strict": "拉紧，严格",
    "sum": "拿，取", "tact": "触，感觉", "tail": "切，割", "techn": "技艺，工艺",
    "termin": "界限，末端", "terr": "土地，恐惧", "tribut": "给予，进贡", "trud": "推，冲",
    "ultim": "最后", "umbr": "影子", "us": "用", "ut": "用", "vag": "游荡",
    "van": "空，无", "vari": "变化，多样", "vig": "活力，生命", "vit": "生命",
    "volv": "滚，卷", "vulg": "平民，普通", "war": "注意，警惕",
    "scribe": "写", "nect": "连接", "mun": "公共", "fend": "击退，防御",
    "crease": "增长", "cline": "倾斜", "sider": "星，考虑", "prise": "拿，抓",
    "vance": "前进", "mire": "惊奇，泥沼", "velop": "包，裹", "stroy": "建造",
    "vey": "看，运", "fuse": "流，灌注", "sume": "拿，取", "vide": "看，分开",

}

# 高危短前缀：只允许拆出已知词根，防止 ad+dress / com+mon 式误拆
RISKY_SHORT = {"de", "en", "ad", "be", "se", "ob", "com", "con", "col", "cor"}

# 规则会误拆、需整词记忆的常见词（宁可少拆，不可拆错）
NO_SPLIT = {
    # 规则会误拆、需整词记忆的常见词（宁可少拆，不可拆错）
    "unit", "unite", "union", "unique", "uniform", "universe", "until", "uncle",
    "syntax", "symbol", "system", "sun", "sure", "supreme", "surgery",
    "remain", "result", "present", "president", "pretty", "prepare", "price",
    "promise", "proper", "protect", "provide", "prove", "public", "prompt",
    "advice", "advise", "advertise", "content", "common", "continue", "control",
    "compare", "complete", "command", "comfort", "company", "deliver",
    "believe", "begin", "behind", "secure", "observe", "obvious", "occasion", "offer",
}


def analyze(word: str) -> dict | None:
    """把单词拆成 前缀+词根+后缀，返回 None 表示无常见词缀。"""
    w = (word or "").strip().lower()
    if len(w) < 5:
        return None
    # 后缀：先匹配最长的
    words = _word_set()
    suffix = suffix_mean = ""
    for suf, mean, _pri in sorted(SUFFIXES, key=lambda x: -len(x[0])):
        if w.endswith(suf) and len(w) - len(suf) >= MIN_ROOT:
            root_candidate = w[: len(w) - len(suf)]
            # 弱后缀且词根不成词 -> 大概率误判（如 sixteen 拆成 sixt+en），跳过
            if suf not in STRONG_SUFFIXES and root_candidate not in words:
                continue
            suffix, suffix_mean = suf, mean
            break
    root = w[: len(w) - len(suffix)] if suffix else w
    # 词根展示：y->i 还原（happi -> happy），仅当还原后是真实单词
    root_display = root
    if root.endswith("i") and len(root) > 3 and (root[:-1] + "y") in words:
        root_display = root[:-1] + "y"
    # 黑名单：规则会误拆的整词，直接不拆（宁可少拆，不可拆错）
    if w in NO_SPLIT:
        return None
    prefix = prefix_mean = ""
    # 词根本身已是词库中的单词（如 relation+ship），不再拆前缀
    if not (suffix and root in words):
        for pre, mean, _pri in sorted(PREFIXES, key=lambda x: -len(x[0])):
            if root.startswith(pre) and len(root) - len(pre) >= MIN_ROOT:
                # 拆前缀后剩下的词根尽量是"像词"的（在词库中或已知词根）
                rest = root[len(pre):]
                if len(pre) >= 4:
                    ok = rest in words or len(rest) >= 4
                elif pre in RISKY_SHORT:
                    # 高危短前缀（de/en/ad/be/se/ob/com/con/col/cor）：只认已知词根，防 ad+dress 式误拆
                    ok = rest in ROOT_MEANINGS
                else:
                    ok = rest in words or rest in ROOT_MEANINGS
                if ok:
                    prefix, prefix_mean = pre, mean
                    root = rest
                    root_display = root
                    break
    if not prefix and not suffix:
        return None
    return {
        "word": word,
        "prefix": prefix, "prefix_mean": prefix_mean,
        "root": root_display,
        "root_mean": ROOT_MEANINGS.get(root_display, ROOT_MEANINGS.get(root, "")),
        "suffix": suffix, "suffix_mean": suffix_mean,
    }


def _word_set():
    with _lock:
        if "words" not in _cache:
            words = set()
            for name in ("vocab_zhongkao.json", "vocab_zhuanshengben.json", "vocab_cet4.json"):
                try:
                    data = json.loads((_DATA / name).read_text(encoding="utf-8"))
                    words.update(x["word"].lower() for x in data)
                except Exception:
                    logger.debug("词表加载失败 %s", name, exc_info=True)
            _cache["words"] = words
        return _cache["words"]


def related_words(word: str, limit: int = 4) -> list[str]:
    """派生词推荐：同根词（加常见后缀/前缀且存在于词库）。"""
    w = (word or "").strip().lower()
    if len(w) < 3:
        return []
    a = analyze(w)
    base = a["root"] if a else w
    words = _word_set()
    out = []
    for suf in ("ness", "ly", "ful", "less", "tion", "ment", "ing", "ed",
                "er", "able", "y", "al", "ize", "ity", "ous", "ive"):
        cand = base + suf
        if cand != w and cand in words:
            out.append(cand)
        if len(out) >= limit:
            break
    # 前缀派生：un/re/dis 等
    for pre in ("un", "re", "dis", "mis", "im", "in", "non", "over", "under"):
        cand = pre + base
        if cand != w and cand in words and cand not in out:
            out.append(cand)
        if len(out) >= limit:
            break
    return out[:limit]
