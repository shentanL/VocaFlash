# FINAL_DATA_DICTIONARY

> 由 `backend/scripts/generate_docs.py` 从生产库 schema 生成。

共 39 张表。

## ability_events（12 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| word_id | INTEGER | None |  |
| dim | TEXT | None | 是 |
| mode | TEXT | '' |  |
| correct | INTEGER | 0 |  |
| quality | INTEGER | 0 |  |
| ts | TEXT | '' |  |
| source | TEXT | '' |  |
| meta | TEXT | '' |  |

## custom_questions（5 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| question | TEXT | None | 是 |
| options | TEXT | '' |  |
| correct_answer | TEXT | '' |  |
| explanation | TEXT | '' |  |
| category | TEXT | '' |  |
| image_path | TEXT | '' |  |
| created_at | TEXT | datetime('now','localtime') |  |
| source | TEXT | '' |  |
| context | TEXT | '' |  |
| qtype | TEXT | '' |  |
| difficulty | INTEGER | 2 |  |

## daily_settlements（338 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| session_id | INTEGER | None | 是 |
| date | TEXT | None | 是 |
| new_count | INTEGER | 0 |  |
| review_count | INTEGER | 0 |  |
| correct | INTEGER | 0 |  |
| wrong | INTEGER | 0 |  |

## daily_stats（101 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| date | TEXT | None |  |
| new_count | INTEGER | 0 |  |
| review_count | INTEGER | 0 |  |
| correct | INTEGER | 0 |  |
| wrong | INTEGER | 0 |  |
| study_seconds | INTEGER | 0 |  |
| source | TEXT | 'legacy' |  |

## daily_stats_historical_backup（69 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| date | TEXT | None |  |
| new_count | INT | None |  |
| review_count | INT | None |  |
| correct | INT | None |  |
| wrong | INT | None |  |
| study_seconds | INT | None |  |

## daily_stats_quarantine（26 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| date | TEXT | None |  |
| new_count | INTEGER | None |  |
| review_count | INTEGER | None |  |
| correct | INTEGER | None |  |
| wrong | INTEGER | None |  |
| study_seconds | INTEGER | None |  |
| reason | TEXT | None |  |
| moved_at | TEXT | None |  |

## decks（3 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| key | TEXT | None | 是 |
| name | TEXT | None | 是 |
| level | INTEGER | 0 | 是 |
| description | TEXT | '' |  |
| total_words | INTEGER | 0 |  |

## delayed_tests（777 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| word_id | INTEGER | None | 是 |
| window_hours | INTEGER | None | 是 |
| due_at | TEXT | None | 是 |
| tested_at | TEXT | '' |  |
| correct | INTEGER | -1 |  |
| quality | INTEGER | 0 |  |
| status | TEXT | 'pending' |  |

## essay_reviews（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| prompt | TEXT | '' |  |
| essay | TEXT | '' |  |
| review | TEXT | '' |  |
| source | TEXT | '' |  |
| created_at | TEXT | None |  |

## exam_dates（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| name | TEXT | None | 是 |
| exam_date | TEXT | None | 是 |
| exam_type | TEXT | 'other' |  |
| created_at | TEXT | datetime('now','localtime') |  |

## grammar_seen（35 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| question_no | INTEGER | None |  |
| seen | INTEGER | 0 | 是 |
| correct | INTEGER | 0 | 是 |
| last_seen | TEXT | '' |  |

## phrase_done（40 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| date | TEXT | None |  |

## phrase_event（0 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| phrase | TEXT | None | 是 |
| rating | INTEGER | None | 是 |
| formal | INTEGER | 1 | 是 |
| day | TEXT | None | 是 |
| ts | TEXT | None | 是 |
| request_id | TEXT | None |  |
| due_after | TEXT | None |  |
| interval_days | INTEGER | None |  |

## phrase_request（0 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| request_id | TEXT | None |  |
| phrase | TEXT | None |  |
| result | TEXT | None |  |
| ts | TEXT | None |  |

## phrase_review（290 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| phrase | TEXT | None |  |
| due_date | TEXT | None |  |
| interval_days | INTEGER | 1 |  |
| reps | INTEGER | 0 |  |
| last_review | TEXT | None |  |
| correct | INTEGER | 0 |  |
| wrong | INTEGER | 0 |  |
| stability | REAL | None |  |
| difficulty | REAL | None |  |
| fsrs_state | INTEGER | 1 |  |
| fsrs_step | INTEGER | 0 |  |
| lapses | INTEGER | 0 |  |

## practice_sessions（161 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| session_id | INTEGER | None |  |
| kind | TEXT | None | 是 |
| state | TEXT | None | 是 |
| updated_at | TEXT | '' |  |

## practice_stats（3 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| qtype | TEXT | None | 是 |
| correct | INTEGER | 0 |  |
| wrong | INTEGER | 0 |  |
| selfcheck | INTEGER | 0 |  |
| date | TEXT | date('now','localtime') |  |

## reading_causes（0 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| pid | INTEGER | None | 是 |
| question_no | TEXT | None | 是 |
| choice | TEXT | '' |  |
| causes | TEXT | '' |  |
| ts | TEXT | '' |  |

## reading_explanations（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| pid | INTEGER | None | 是 |
| question_no | TEXT | None | 是 |
| status | TEXT | 'ai_draft' | 是 |
| evidence | TEXT | '' |  |
| analysis | TEXT | '' |  |
| wrong_options | TEXT | '' |  |
| causes | TEXT | '' |  |
| model | TEXT | '' |  |
| created_at | TEXT | '' |  |

## review_state（3677 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| word_id | INTEGER | None |  |
| n | INTEGER | 0 |  |
| interval_days | INTEGER | 0 |  |
| ease | REAL | 2.5 |  |
| due_date | TEXT | '' |  |
| consecutive_correct | INTEGER | 0 |  |
| consecutive_wrong | INTEGER | 0 |  |
| mastered | INTEGER | 0 |  |
| collected | INTEGER | 0 |  |
| stability | REAL | 0 |  |
| difficulty | REAL | 0 |  |
| fsrs_state | INTEGER | 1 |  |
| fsrs_step | INTEGER | 0 |  |
| last_review | TEXT | '' |  |
| reps | INTEGER | 0 |  |
| lapses | INTEGER | 0 |  |
| mastery_state | TEXT | 'learning' |  |
| mastery_src | TEXT | '' |  |

## rhythm_log（15 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| date | TEXT | None | 是 |
| kind | TEXT | None | 是 |
| done | INTEGER | 0 |  |
| word_count | INTEGER | 0 |  |

## session_answers（10966 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| session_id | INTEGER | None | 是 |
| word_id | INTEGER | None | 是 |
| quality | INTEGER | None | 是 |
| response_time_ms | INTEGER | 0 |  |
| is_new | INTEGER | 0 |  |
| answered_at | TEXT | '' |  |
| event_type | TEXT | 'legacy' |  |
| is_formal | INTEGER | 1 |  |
| modality | TEXT | 'recall' |  |
| first_try_correct | INTEGER | -1 |  |
| attempts | INTEGER | 1 |  |
| saw_answer | INTEGER | 0 |  |
| hints_used | INTEGER | 0 |  |

## session_cards（17937 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| session_id | INTEGER | None | 是 |
| word_id | INTEGER | None | 是 |
| is_new | INTEGER | 0 |  |
| position | INTEGER | 0 |  |
| is_recall | INTEGER | 0 |  |
| reason | TEXT | '' |  |

## session_retry（555 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| session_id | INTEGER | None | 是 |
| word_id | INTEGER | None | 是 |
| is_new | INTEGER | 0 |  |
| position | INTEGER | 0 |  |
| consumed | INTEGER | 0 |  |

## speak_stats（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| date | TEXT | date('now','localtime') |  |
| attempts | INTEGER | 0 |  |

## study_sessions（489 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| deck_id | INTEGER | None |  |
| session_type | TEXT | 'normal' |  |
| started_at | TEXT | None |  |
| ended_at | TEXT | None |  |
| new_count | INTEGER | 0 |  |
| review_count | INTEGER | 0 |  |
| correct | INTEGER | 0 |  |
| wrong | INTEGER | 0 |  |
| streak_best | INTEGER | 0 |  |
| settled_at | TEXT | '' |  |
| rule_version | TEXT | '' |  |

## synonym_done（36 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| date | TEXT | None |  |

## translate_done（22 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| sid | INTEGER | None |  |
| mode | TEXT | None |  |
| verdict | TEXT | None |  |
| answer | TEXT | None |  |
| ts | TEXT | None |  |
| cause | TEXT | '' |  |
| due_date | TEXT | None |  |
| step | INTEGER | 0 |  |

## translate_log（33 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| sid | INTEGER | None |  |
| mode | TEXT | None |  |
| answer | TEXT | None |  |
| verdict | TEXT | None |  |
| cause | TEXT | None |  |
| ts | TEXT | None |  |
| analysis | TEXT | '' |  |
| tense | TEXT | '' |  |
| pattern | TEXT | '' |  |
| comment | TEXT | '' |  |

## translate_request（18 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| request_id | TEXT | None |  |
| sid | INTEGER | None |  |
| mode | TEXT | None |  |
| answer | TEXT | None |  |
| result | TEXT | None |  |
| ts | TEXT | None |  |

## tutorial_ex_done（2 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| tutorial_id | INTEGER | None |  |
| score | INTEGER | 0 |  |
| total | INTEGER | 0 |  |
| best_streak | INTEGER | 0 |  |
| done_at | TEXT | '' |  |

## tutorial_ex_records（9 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| tutorial_id | INTEGER | None | 是 |
| q_idx | INTEGER | None | 是 |
| picked | TEXT | '' |  |
| correct | INTEGER | 0 |  |
| answer | TEXT | '' |  |
| explanation | TEXT | '' |  |

## tutorial_follow_done（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| tutorial_id | INTEGER | None |  |
| total | INTEGER | 0 |  |
| done_at | TEXT | '' |  |

## tutorial_follow_records（5 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| tutorial_id | INTEGER | None | 是 |
| card_idx | INTEGER | None | 是 |
| picked | TEXT | '' |  |
| correct | INTEGER | 0 |  |
| answer | TEXT | '' |  |
| explanation | TEXT | '' |  |

## tutorial_progress（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| tutorial_id | INTEGER | None |  |
| done | INTEGER | 0 |  |
| speed | INTEGER | 0 |  |
| ex_best | INTEGER | None |  |
| ex_total | INTEGER | None |  |
| updated_at | TEXT | None |  |

## vocab_notes（6 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| word | TEXT | None | 是 |
| phonetic | TEXT | '' |  |
| meaning | TEXT | '' |  |
| example | TEXT | '' |  |
| context_sentence | TEXT | '' |  |
| source_desc | TEXT | '' |  |
| created_at | TEXT | datetime('now','localtime') |  |

## word_ability（3 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| word_id | INTEGER | None | 是 |
| dim | TEXT | None | 是 |
| attempts | INTEGER | 0 |  |
| correct | INTEGER | 0 |  |
| last_ts | TEXT | '' |  |

## words（11809 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| deck_id | INTEGER | None | 是 |
| word | TEXT | None | 是 |
| phonetic | TEXT | '' |  |
| meaning | TEXT | None | 是 |
| example | TEXT | '' |  |
| example_cn | TEXT | '' |  |
| example_video | TEXT | '' |  |
| mnemonic | TEXT | '' |  |
| exam_freq | INTEGER | 0 |  |
| in_zsb_syllabus | INTEGER | 0 |  |
| image_url | TEXT | None |  |
| image_thumb | TEXT | None |  |
| image_tags | TEXT | None |  |
| image_query | TEXT | None |  |
| image_audit | INTEGER | None |  |
| image_audit_note | TEXT | None |  |
| image_audit2 | INTEGER | None |  |
| image_prompt | TEXT | None |  |
| image_source | TEXT | None |  |
| image_manual | INTEGER | None |  |
| image_audit3 | INTEGER | None |  |

## wrong_questions（1 行）

| 列 | 类型 | 默认 | 非空 |
|---|---|---|---|
| id | INTEGER | None |  |
| source_type | TEXT | 'auto' |  |
| source_desc | TEXT | '' |  |
| question | TEXT | None | 是 |
| options | TEXT | '' |  |
| correct_answer | TEXT | '' |  |
| user_answer | TEXT | '' |  |
| explanation | TEXT | '' |  |
| image_path | TEXT | '' |  |
| category | TEXT | '' |  |
| wrong_count | INTEGER | 1 |  |
| correct_count | INTEGER | 0 |  |
| mastered | INTEGER | 0 |  |
| created_at | TEXT | datetime('now','localtime') |  |
| last_wrong_at | TEXT | '' |  |
| context | TEXT | '' |  |
| reason | TEXT | '' |  |

