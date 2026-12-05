# V2.1 抽词对照模拟（12 场景）

数据源：`vocabflash.db`（只读副本）· 2026-12-05

> 只比较排序/配额差异，**不声称验证真实学习效果**。

| 场景 | 到期 | 旧:高危占比 | 新:高危占比 | 旧:频率和 | 新:频率和 | Jaccard |
|---|---|---|---|---|---|---|
| 1_partial_learned(真实快照) | 46 | 0.0435 | 0.0435 | 42 | 42 | 1.0 |
| 2_fresh_user(无历史) | 0 | None | None | None | None | None |
| 3_new_pool_exhausted | 46 | 0.0435 | 0.0435 | 42 | 42 | 1.0 |
| 4_many_due(300) | 154 | 1.0 | 1.0 | 189 | 232 | 0.7544 |
| 5_many_mastered_old | 43 | 0.0465 | 0.0465 | 42 | 42 | 1.0 |

## 其他场景

- **6_boost**：`{'deck': 'zhongkao', 'new_rule': [30, 70], 'old_rule': [30, 70], 'flow_adjustment': 0}`
- **7_cooldown**：`{'deck': 'zhongkao', 'new_rule': [2, 98], 'old_rule': [2, 98], 'flow_adjustment': -28}`
- **8_multi_session_same_day**：`{'deck': 'zhongkao', 'new_rule': [10, 90], 'old_rule': [10, 90]}`
- **9_cross_deck_duplicates**：`{'duplicate_words': 3795, 'note': '新词池按词形去重；复习只归 deck_id 最小的库'}`
- **10_many_unfinished**：`{'unfinished': 40, 'note': '续接只取上一场未答卡，且需仍在今日卡组'}`
- **11_empty_collected_bedtime**：`{'kind': 'due_fallback', 'cards': 10}`
- **12_tier_shortage**：`{'tier_sizes': {'basic': 2240, 'core': 1496, 'advanced': 455}, 'note': '某层不足时按档位顺序补齐'}`