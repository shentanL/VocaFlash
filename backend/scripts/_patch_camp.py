# -*- coding: utf-8 -*-
"""study.py：热血打字闯关/无尽词库 → 专升本核心词汇"""
import io

P = r"app\core\study.py"
src = io.open(P, encoding="utf-8").read()

# 1) 更新 CAMP_COUNTS 注释
old_comment = '''# 闯关地图每关词数（与前端 CAMP_LEVELS.words 一致）
# 词源 = 背单词当前选的词库；难度 = 在该词库内按 长度(主)+分层(次) 由易到难分级'''
new_comment = '''# 闯关地图每关词数（与前端 CAMP_LEVELS.words 一致）
# 词源 = 浙江专升本「核心词汇」（zhuanshengben core 层，1499 词），
#       全部关卡（含已打过的）统一从该核心词池按 长度 由易到难分段取词。'''
assert old_comment in src
src = src.replace(old_comment, new_comment, 1)

# 2) 新增 _core_campaign_words 方法（插在 _difficulty_sorted_words 之后）
old_anchor = '''    def start_session(self, deck_key: str, session_type: SessionType,'''
new_method = '''    def _core_campaign_words(self, deck_id: int) -> list:
        """热血打字词库 = 浙江专升本「核心词汇」：只取 core 层，按长度由易到难。"""
        from ..vocab_features import tier_of as _tier_of
        words = [w for w in self.db.all_words(deck_id)
                 if len(w["word"]) >= 3 and w["word"].isalpha() and not w["word"].isupper()
                 and _tier_of(w["word"]) == "core"]
        words.sort(key=lambda w: (len(w["word"]), w["word"]))
        return words

    def start_session(self, deck_key: str, session_type: SessionType,'''
assert old_anchor in src
src = src.replace(old_anchor, new_method, 1)

# 3) 闯关/无尽分支改用核心词库
old_branch = '''        if campaign_level is not None or endless_wave is not None:
            # 热血打字：用「背单词当前选的词库」，在该词库内按难度由易到难取词
            sorted_words = self._difficulty_sorted_words(deck_id)'''
new_branch = '''        if campaign_level is not None or endless_wave is not None:
            # 热血打字：词库固定为浙江专升本「核心词汇」，全部关卡统一取核心词
            deck_id = self.db._deck_id("zhuanshengben") or deck_id
            sorted_words = self._core_campaign_words(deck_id)'''
assert old_branch in src
src = src.replace(old_branch, new_branch, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("study.py patched")
