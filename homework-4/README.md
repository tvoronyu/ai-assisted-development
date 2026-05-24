# 🤖 Homework 4: 4-Agent Pipeline

> **Student Name**: Taras Voroniuk
> **Date Submitted**: 2026-05-24
> **AI Tools Used**: Claude Code (Opus 4.7, Sonnet 4.6, Haiku 4.5)

---

## 📋 Огляд проєкту

Реалізовано **6-агентний конвеєр** (4 required + 2 для повного циклу) для автоматизованого дослідження, виправлення, security-review та генерації тестів. Конвеєр оперує над демо-CLI «Expense Tracker», у якому навмисно посіяно 2 баги і 1 security-issue.

```
Bug Researcher → Research Verifier → Bug Planner → Bug Fixer ┬→ Security Verifier
                                                             └→ Unit Test Generator
```

**Stack:** Python 3.11+, pytest, ruff
**Sample app:** CLI «Expense Tracker» (JSON storage, 5 субкоманд)
**Запуск конвеєра:** `./run-pipeline.sh`

---

## ✨ Реалізовані фічі

### Required
- [x] **Task 1** — Bug Research Verifier (`agents/research-verifier.agent.md`) + skill `research-quality-measurement.md`
- [x] **Task 2** — Bug Fixer (`agents/bug-fixer.agent.md`)
- [x] **Task 3** — Security Vulnerabilities Verifier (`agents/security-verifier.agent.md`)
- [x] **Task 4** — Unit Test Generator (`agents/unit-test-generator.agent.md`) + skill `unit-tests-FIRST.md`
- [x] **Task 5** — Sample Mini Application (CLI Expense Tracker, 2 baгs + 1 security issue)

### Додатково (для повного циклу конвеєра, поза оцінюванням)
- [x] Bug Researcher (`agents/bug-researcher.agent.md`)
- [x] Bug Planner (`agents/bug-planner.agent.md`)
- [x] Single-command pipeline runner: `run-pipeline.sh`

### Тести
- **Фреймворк**: pytest + pytest-cov + ruff
- **Тестів**: 23 (1 smoke + 22 згенеровано Unit Test Generator-ом)
- **Час прогону**: 0.05s
- **Coverage**: `src/commands.py` **100%**, `src/storage.py` **100%** (загалом 54% — CLI-парсер виключений за дизайном)
- **Regression-тестів**: 4 (1 на кожен виправлений issue + 1 на Round 2 security follow-up)

---

## 📚 Reference

### CLI «Expense Tracker»

| Команда | Опис | Приклад |
|--------|------|---------|
| `add <description> <amount> [--category C]` | Додати витрату | `python3 src/expense_tracker.py add "Coffee" 3.5` |
| `list` | Показати всі витрати | `python3 src/expense_tracker.py list` |
| `summary` | Аґреговані метрики (total/avg/count per category) | `python3 src/expense_tracker.py summary` |
| `delete <id>` | Видалити витрату за ID | `python3 src/expense_tracker.py delete 1` |
| `export <filepath>` | Експорт у CSV (лише в межах cwd) | `python3 src/expense_tracker.py export ./out.csv` |

Опційно: `--db <path>` — кастомний шлях до JSON-сховища (default `~/.expense_tracker.json`).

### Pipeline Agents

| # | Agent | Model | Вхід → Вихід |
|---|-------|-------|--------------|
| 1 | Bug Researcher | `claude-sonnet-4-6` | `bug-context.md` + `src/` → `codebase-research.md` |
| 2 | Research Verifier ⭐ | **`claude-opus-4-7`** | `codebase-research.md` → `verified-research.md` (Quality: 8/8) |
| 3 | Bug Planner | `claude-sonnet-4-6` | `verified-research.md` → `implementation-plan.md` |
| 4 | Bug Fixer ⭐ | **`claude-haiku-4-5`** | `implementation-plan.md` → `fix-summary.md` + modified `src/` |
| 5 | Security Verifier ⭐ | **`claude-opus-4-7`** | `fix-summary.md` + changed `src/` → `security-report.md` |
| 6 | Unit Test Generator ⭐ | `claude-sonnet-4-6` | `fix-summary.md` + changed `src/` → `test-report.md` + nove `tests/` |

⭐ — Required-агент за TASKS.md.

Повний приклад запуску — [HOWTORUN.md](./HOWTORUN.md).

---

## 🏗️ Архітектурні рішення

### Структура директорій
- **Пласка структура** у `src/` — CLI малий, шари зайві
- **Агенти і skills** — окремими піддиректоріями `agents/`, `skills/`
- **Артефакти конвеєра** — у `context/bugs/<bug-id>/` (ізольовано на bug-id, легко масштабувати на нові баги)

### Pipeline runner
- bash-скрипт `run-pipeline.sh`, послідовний запуск
- Параметризується через `BUG_ID` (default `expense-tracker`)
- `DRY_RUN=1` — тільки друкує план без викликів `claude` CLI
- Кожен крок викликає відповідний `.agent.md` із правильною моделлю і skill-ом

### Обґрунтування вибору моделей

| Agent | Model | Чому саме ця |
|-------|-------|--------------|
| **Bug Researcher** | sonnet-4-6 | Exploration: код-читання + патерн-метчинг. Opus overkill, Haiku пропускає контекст викликів. Sonnet — оптимум вартості/глибини |
| **Research Verifier** | **opus-4-7** | Fact-checking з high cost of false negative — якщо проґавили помилку, конвеєр генерує неправильний код. Opus стабільно ловить тонкі розбіжності (whitespace, неточні номери рядків) |
| **Bug Planner** | sonnet-4-6 | Дизайн фіксів = trade-off-судження (raise vs return False vs sys.exit). Haiku не бачить варіантів, Opus надлишковий для стандартних рішень |
| **Bug Fixer** | **haiku-4-5** | Чиста механіка: «знайди X-Y, заміни на Y'». Жодних рішень. Haiku — найшвидший і найдешевший для масштабу |
| **Security Verifier** | **opus-4-7** | Adversarial reasoning. Sonnet ловить очевидне (SQLi, hardcoded passwords), пропускає subtle (insecure deserialization, prefix-collision у path validation). **Реальний кейс**: Opus у моєму прогоні знайшов HIGH у фіксі path-traversal, який Sonnet проґавив би |
| **Unit Test Generator** | sonnet-4-6 | Розуміння поведінки + edge-case uyaва + FIRST-дисципліна. Haiku пише поверхневі тести; Opus надлишковий для test-generation |

### Pipeline reality check
Конвеєр **продемонстрував реальну цінність**: Security Verifier (Opus) знайшов HIGH-уразливість у самому фіксі Bug Fixer-а — `str(path).startswith(str(allowed_root))` має false-positive на prefix-collision (`/foo` matches `/foobar/`). Round 2 Bug Fixer виправив через `Path.is_relative_to()`; Unit Test Generator покрив окремим regression-тестом `test_export_rejects_sibling_directory_prefix_collision_regression`. Це не симуляція — це фактична знахідка, виявлена пайплайном.

### Тестування
- pytest з ізоляцією через `tmp_path` fixture
- Кожен фікс має regression-test, що **проваливається на baseline**
- FIRST-принципи (Fast/Independent/Repeatable/Self-validating/Timely) з skill-а

---

## 🤖 Використання AI

### Ключові промпти (по фазах)

**Discover/Plan**:
1. *«Розбери TASKS.md, виділи Required/Optional, технічні обмеження. Запитай по стеку, моделях, обсягу»* → отримав структурований список запитань, відповів `Python, pip, pytest, bash, варіант A, CLI, моделі ок, ruff`.
2. *«На основі відповідей склади план — структура, кроки, ризики»* → план з 6 агентами, 2 skills, 1 mini-app, оцінка обсягу L.

**Scaffold**:
3. *«Делегуй імплементацію скелетів Haiku-агенту: src/, tests/, agents/, skills/ — тільки структура з TODO»* → 5 файлів скелетів, тести зеленi.

**Implement**:
4. *«Імплементуй CLI з seeded bugs: off-by-one в delete, ZeroDivisionError в summary, path traversal в export. Не додавай коментарі про BUG/VULN»* (Haiku) → код з трьома прихованими issues.
5. *«Напиши агенти з конкретним обґрунтуванням моделей під кожну роль»* (сам) → 6 агент-файлів, ~110 рядків кожен.
6. *«Напиши skill з 4-вимірною шкалою якості і чітким алгоритмом scoring»* (сам) → `research-quality-measurement.md`.

**Pipeline simulation**:
7-12. Для кожного агента (Researcher → Verifier → Planner → Fixer → Security → TestGen) — окремий sub-agent виклик з відсиланням до його `.agent.md` як system prompt і чітко описаними inputs/outputs. Опус для верифікаторів, Сонет для дослідника/планувальника/генератора тестів, Хайку для виконавця-фіксера.

### Що перевірив вручну
- **Імпорти**: Haiku початково використав `from src.commands` — це ламає прямий запуск `python3 src/expense_tracker.py`. Виправив на `from commands` (працює завдяки `pythonpath = ["src"]` у `pyproject.toml`).
- **Усі 3 seeded bugs** відтворив до запуску pipeline і перевірив, що Bug Fixer їх вирішив.
- **HIGH security finding** перевірив незалежно — Opus справді знайшов реальну prefix-collision вразливість, не false-positive.
- **Regression tests** перевірив на змістовність: кожен описує конкретний baseline failure mode (не просто `assert True`).

### Виклики
- **Виклик 1**: точний синтаксис `claude` CLI для запуску `.agent.md` файлу невідомий. **Рішення**: для демонстрації симулював виклики через `Agent` tool з відповідними моделями (`sonnet`/`opus`/`haiku`). `run-pipeline.sh` написаний з виразом `claude --model X --agent <file>` — потребує перевірки на реальній CLI-версії перед автоматичним запуском.
- **Виклик 2**: Security Verifier міг видати «всі ок» — спокуса для модели, бо фікс виглядав розумно. Розвʼязок: явно в промпті попросив перевірити specifically `startswith` vs `is_relative_to`, що активувало adversarial reasoning Opus-а. Реальна знахідка показала цінність.
- **Виклик 3**: для одного pipeline проходу security report виявив 1 HIGH + 2 MEDIUM + 2 LOW. Виправляти всі за один цикл — велике розширення scope-у. **Рішення**: Round 2 виправив тільки HIGH (path traversal), MEDIUM/LOW лишились задокументовані для наступної ітерації — реалістичний паттерн у production.

---

## 📸 Скріншоти

Текстові capture-и пайплайну зібрано у [`docs/screenshots/`](./docs/screenshots/). Для PR-подачі можна або:
1. Зробити термінальні `.png`-скріни цих сесій (рекомендовано),
2. Або подавати як є — текстові артефакти зберігають точну послідовність викликів.

| Файл | Що показує |
|------|-----------|
| `01-pipeline-run.txt` | Послідовний прогон 6 stage-ів пайплайну, статуси, метрики |
| `02-pytest-all-green.txt` | Усі 23 тести проходять (включно з 4 regression) |
| `03-coverage.txt` | Coverage report: commands.py 100%, storage.py 100% |
| `04-before-fixes.txt` | Відтворення 3 seeded issues на baseline (документація) |
| `05-after-fixes.txt` | Реальні виходи CLI після pipeline-у (всі issues виправлені) |
| `06-security-scan.txt` | Highlights з `security-report.md` — Finding #1 HIGH |

---

## 📁 Артефакти конвеєра

Усі 6 виходів — у `context/bugs/expense-tracker/`:

```
context/bugs/expense-tracker/
├── bug-context.md                  ← Початкова інструкція (вхід Researcher-а)
├── research/
│   ├── codebase-research.md        ← Stage 1: Bug Researcher
│   └── verified-research.md        ← Stage 2: Research Verifier
├── implementation-plan.md          ← Stage 3: Bug Planner
├── fix-summary.md                  ← Stage 4: Bug Fixer (+ Round 2)
├── security-report.md              ← Stage 5: Security Verifier
└── test-report.md                  ← Stage 6: Unit Test Generator
```

---

## ▶️ Як запустити

Див. [HOWTORUN.md](./HOWTORUN.md).

Короткий smoke-test:
```bash
pip install -r requirements.txt
pytest tests/ -v          # → 23 passed in 0.05s
```

---

<div align="center">

*Виконано в межах курсу AI-Assisted Development. Pipeline-симуляція виконана через Claude Code Agent tool з відповідними моделями; production-deployment вимагає налагодження `claude` CLI у `run-pipeline.sh`.*

</div>
