
# VITA-EXP-004 — Temporal Continuity of Character Experience

**Project:** VITA-NPS11  
**Architecture:** C3A  
**Version:** 0.1.0-draft  
**Status:** SPECIFICATION DRAFT  
**Author:** Хальвита Евгений Александрович (HALVITA)

---

## 1. Objective

Проверить, сохраняет ли VITA-NPS11 причинную непрерывность индивидуального опыта персонажа после перезапуска процесса и как система обрабатывает поздно поступившие и противоречащие сведения.

Эксперимент проверяет фактические возможности существующей C3A-реализации.

Он не проверяет сознание, человекоподобное мышление, полноценную автономность NPC или психологическую достоверность.

## 2. Hypothesis

**H1:** Индивидуальный опыт персонажа сохраняется после перезапуска процесса, остаётся связанным с исходным событием и может быть извлечён позднее. Поздно поступившие и противоречащие сведения обрабатываются без повреждения уже сохранённой причинной истории.

H1 считается подтверждённой только в пределах проверенных сценариев.

Безопасное отклонение позднего события не считается полноценным replay. Сохранение противоречащих записей не считается пересмотром убеждений.

## 3. Experimental constraints

- Не использовать LLM для формирования решений.
- Не изменять World Truth через память или восприятие.
- Не подменять индивидуальные PerceptionRecord полным WorldEvent.
- Использовать существующие C3A-механизмы.
- Все временные метки должны быть timezone-aware.
- Сценарии должны быть детерминированными.
- Каждый результат должен быть воспроизводим.
- Все изменения должны сохранять транзакционные гарантии.

## 4. Scenario

### Characters

Используются два персонажа:

- CHARACTER_A — участник первого события.
- CHARACTER_B — участник и свидетель последующих событий.

### Events

Минимальный набор:

1. EVT-001 — исходное событие, полученное обоими персонажами с разными индивидуальными восприятиями.
2. EVT-002 — последующее событие, связанное с первым.
3. EVT-003 — событие, информация о котором противоречит ранее сохранённому восприятию.
4. EVT-LATE — событие, поступающее после сохранения более позднего события, но имеющее более раннее occurred_at.

### Process restart

1. Создать SQLite database.
2. Обработать EVT-001 и EVT-002.
3. Сохранить индивидуальные записи и последствия.
4. Закрыть SQLiteStore.
5. Создать новый SQLiteStore с тем же путём к базе.
6. Повторно извлечь память и состояние.
7. Обработать EVT-003.
8. Проверить EVT-LATE.

## 5. Scenarios

### SC-001 — Baseline continuity

Проверяется:

- сохранение WorldEvent;
- сохранение индивидуальных PerceptionRecord;
- связь trace с исходным event_id;
- извлечение памяти после перезапуска;
- сохранение последствий;
- сохранение CharacterState;
- корректность повторного чтения данных.

Expected result:

Все ранее зафиксированные данные доступны после перезапуска и сохраняют исходные идентификаторы и связи.

### SC-002 — Late event

Проверяется поступление EVT-LATE с occurred_at, предшествующим последнему уже сохранённому событию.

Текущее поведение SQLiteStore:

- выбрасывается EventChronologyError;
- EVT-LATE не добавляется;
- ранее сохранённые события остаются неизменными;
- event hash chain остаётся валидной;
- последующая корректная запись возможна.

Expected result:

Позднее событие безопасно отклоняется без повреждения истории.

Это проверка контролируемого отказа, а не replay или интеграции поздней информации в память персонажа.

### SC-003 — Contradictory information

Два отдельных события создают противоречащие друг другу индивидуальные записи восприятия.

Проверяется:

- сохранение обеих записей;
- независимость trace_id;
- сохранение event_id;
- отсутствие перезаписи предыдущего следа;
- извлечение обеих записей после перезапуска;
- сохранение исходных сведений о времени и источнике.

Expected result:

Обе записи остаются доступными. Система не должна автоматически объявлять одну из них объективной истиной.

Этот сценарий не проверяет полноценное belief revision.

## 6. Seven verification points

| № | Проверка | Условие прохождения |
|---|---|---|
| 1 | Individual experience | Каждый персонаж имеет собственные записи восприятия |
| 2 | Memory persistence | Записи извлекаются после перезапуска |
| 3 | Causal continuity | PerceptionRecord сохраняет корректную связь с WorldEvent |
| 4 | State continuity | CharacterState и последствия сохраняются без необоснованного изменения |
| 5 | Late event handling | Поздняя запись безопасно отклоняется по действующей политике хронологии |
| 6 | Contradictory information | Противоречащие записи сохраняются независимо, без автоматической подмены |
| 7 | World Truth integrity | Эксперимент не изменяет ранее сохранённое объективное событие |

## 7. Metrics

| Metric | Type | Pass condition |
|---|---|---|
| causal_chain_preserved | bool | Все проверяемые связи event → trace → consequence корректны |
| memory_retrieval_hit | bool | Ожидаемые trace извлечены после restart |
| state_transition_correct | bool | Полученное состояние соответствует заранее заданному эффекту |
| restart_continuity | bool | Сохранённые данные доступны после повторного открытия БД |
| late_event_handled | bool | EVT-LATE отклонено ожидаемым способом, без повреждения истории |
| contradictory_info_handled | bool | Обе записи сохранены независимо и доступны после restart |

`llm_wrote_to_world_truth` исключается из вычисляемых метрик: в проверяемом pipeline нет интегрированного LLM Cognitive Runtime, а потому такой показатель здесь не измеряется.

Отсутствие LLM в эксперименте фиксируется как ограничение, а не как доказательство безопасности будущего LLM runtime.

## 8. Baseline

### PASS

Эксперимент проходит минимальный baseline, если:

- все ожидаемые события сохранены;
- обе индивидуальные перспективы сохранены;
- все проверяемые trace связаны с правильными event_id;
- память извлекается после restart;
- состояние соответствует ожидаемым эффектам;
- позднее событие отклонено без частичных записей;
- противоречащие записи не перезаписывают друг друга;
- event chain и chronology verification возвращают True.

### FAIL

Эксперимент не проходит, если:

- хотя бы один ранее подтверждённый trace потерян;
- нарушена связь trace с исходным событием;
- состояние не соответствует ожидаемому результату;
- повторное открытие базы приводит к потере данных;
- позднее событие повреждает историю;
- противоречащая запись уничтожает или незаметно заменяет предыдущую;
- нарушена целостность event chain.

## 9. Reproducibility

- Fixed seed: 420042
- Experiment version: 0.1.0
- Scenario definitions: version-controlled files
- Database: temporary SQLite database per run
- Randomized decisions: not used
- Time values: explicitly defined in scenario files

Seed фиксируется как параметр отчётности. Поскольку сценарии детерминированы и случайность не используется, seed не влияет на результат.

## 10. Result format

Each run produces:

- `results/exp004-results.json`
- `results/EXP-004_REPORT.md`

JSON must contain:

- experiment_id;
- experiment_version;
- seed;
- execution timestamp;
- scenario results;
- metric values;
- pass/fail;
- error details;
- test environment.

Markdown report must contain:

- hypothesis;
- scenario descriptions;
- execution command;
- numerical results;
- passed checks;
- failed checks;
- limitations;
- untested properties;
- final decision.

## 11. Explicit limitations

This experiment does not validate:

- autonomous belief formation;
- belief revision;
- rumor propagation;
- social information networks;
- LLM-based interpretation;
- autonomous goal formation;
- autonomous decision-making;
- event replay;
- multi-process concurrency;
- human-like memory;
- consciousness or subjective experience.

## 12. Decision gate

EXP-004 does not automatically authorize Cognitive Runtime integration.

A successful result confirms only the tested persistence, causal integrity, restart continuity and controlled handling of the selected information scenarios.

A failed result requires documenting the failure and identifying the responsible component before proceeding.
