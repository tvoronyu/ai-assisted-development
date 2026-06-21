# 🔌 Homework 5: Configure MCP Servers (GitHub, Filesystem, Jira, Custom)

> **Student Name**: Taras Voroniuk
> **Date Submitted**: 2026-06-21
> **AI Tools Used**: Claude Code (Opus 4.8)

---

## 📋 Огляд проєкту

Налаштування **трьох зовнішніх MCP-серверів** (GitHub, Filesystem, Jira) у Claude Code та реалізація **власного MCP-сервера** на FastMCP. Для кожного сервера продемонстровано робочу взаємодію зі скріншотом результату.

**Stack:** Python 3.11+ · FastMCP · pip
**MCP-клієнт:** Claude Code
**Конфігурація:** [`.mcp.json`](./.mcp.json) (project scope)

---

## ✨ Реалізовані задачі

### Required
- [x] **Task 1 — GitHub MCP** ⭐ — офіційний remote-сервер (`https://api.githubcopilot.com/mcp/`, авторизація через PAT `${GITHUB_PAT}`); демо на `tvoronyu/ai-assisted-development`
- [x] **Task 2 — Filesystem MCP** ⭐ — `@modelcontextprotocol/server-filesystem` на `/Users/taras/MyProjects/AI-Assisted`
- [x] **Task 3 — Jira MCP** ⭐⭐ — Atlassian remote; запит *"last 5 bugs"* на проєкті `WD` (WEB Department), колонка `BUGS`
- [x] **Task 4 — Custom FastMCP server** ⭐⭐⭐ — resource `lorem://ipsum[/{word_count}]` + tool `read`

### Тести
- Фреймворк: **pytest** (in-memory FastMCP `Client`)
- Рівень: smoke — перевірка tool `read` і resource на кількість слів

---

## 📚 MCP Servers Reference

| Сервер | Тип / транспорт | Джерело / endpoint | Демо-взаємодія |
|--------|-----------------|--------------------|----------------|
| `github` | remote (http, PAT) | `https://api.githubcopilot.com/mcp/` | list recent PRs / commits |
| `filesystem` | local (stdio, npx) | `@modelcontextprotocol/server-filesystem` → `/Users/taras/MyProjects/AI-Assisted` | list files / read file |
| `jira` | remote (http, OAuth) | `https://mcp.atlassian.com/v1/mcp` | *"last 5 bugs"* на `WD` (status `BUGS`) |
| `lorem-ipsum` | local (stdio, custom) | `custom-mcp-server/server.py` | tool `read(word_count)` |

Повна конфігурація — у [`.mcp.json`](./.mcp.json). Інструкції підключення — у [HOWTORUN.md](./HOWTORUN.md).

### Custom-сервер: API

| Тип | Назва / URI | Параметр | Повертає |
|-----|-------------|----------|----------|
| Resource | `lorem://ipsum` | — | перші 30 слів з `lorem-ipsum.md` |
| Resource (template) | `lorem://ipsum/{word_count}` | `word_count` | перші `word_count` слів |
| Tool | `read` | `word_count` (опц., дефолт `30`) | перші `word_count` слів |

---

## 🧠 Resources vs Tools (MCP)

> Обовʼязкове пояснення згідно з Task 4.

- **Resources** — це URI, з яких Claude може **читати** дані (файли, API, конфіги). Read-only доступ за схемою на кшталт `lorem://ipsum/30`. Викликаються, коли клієнт явно запитує ресурс; дані віддаються лениво (функція виконується в момент запиту).
- **Tools** — це **дії**, які Claude може викликати для виконання операцій (прочитати файл, запустити команду, створити запис). Tool `read` у цьому ДЗ — приклад дії, що повертає текст, обмежений за кількістю слів.

Коротко: **Resource = «отримати дані»**, **Tool = «виконати дію»**. У цьому сервері обидва спираються на спільну логіку `get_words()`, але resource віддає вміст за URI, а tool — за явним викликом з параметром.

---

## 🏗️ Архітектурні рішення

- **Структура:** custom-сервер винесено в окрему директорію `custom-mcp-server/` (вимога Task 4); зовнішні сервери лише конфігуруються через `.mcp.json`.
- **Дизайн custom-сервера:** спільний helper `get_words(word_count=30)` читає `lorem-ipsum.md`; над ним — статичний resource (`lorem://ipsum`, дефолт 30), параметризований resource template (`lorem://ipsum/{word_count}`) і tool `read`. Це уникає дублювання логіки між resource і tool.
- **Транспорт custom:** stdio (`mcp.run()`) — стандарт для локального підключення до Claude Code.
- **Залежності:** pip + `requirements.txt` з явним `fastmcp` (вимога Task 4) і `pytest`.
- **Тестування:** in-memory FastMCP `Client` — без підняття процесу, швидкий smoke.

---

## 🤖 Використання AI

### Ключові промпти
1. **Discover** — витяг `TASKS.md` з репозиторію курсу (`gh api`, без клонування), структуроване розуміння умови та список уточнюючих запитань (стек, клієнт, Jira-проєкт, дизайн custom-сервера).
2. **Plan** — звірка актуальних endpoint-ів через web-пошук: remote GitHub MCP `api.githubcopilot.com/mcp/`, FastMCP API (resource template + tool, stdio), Atlassian Rovo MCP `mcp.atlassian.com/v1/mcp`. Складено план структури і кроків.
3. **Implement (delegate → Haiku sub-agent)** — генерація `custom-mcp-server/server.py` і `test_server.py` за детальною специфікацією (helper `get_words`, статичний + параметризований resource, tool `read`, smoke-тести через in-memory `Client`). Код згенеровано на FastMCP 3.4.2, усі 7 тестів — passed.
4. **Review** — рев'ю згенерованого коду: прибрано невикористаний `import pytest`, спрощено type-hint helper-а `_text`; повторний `pytest` (7/7) після правок.
5. **Конфігурація MCP** — згенеровано `.mcp.json` з 4 серверами; реальний Jira-запит через Atlassian MCP для уточнення цілі (див. «Виклики»).

### Що перевірив вручну
- **Кількість слів** від resource/tool — тести фіксують 30 (дефолт), 5, 7, 10 і overflow 108.
- **Валідність `.mcp.json`** — через `claude mcp list` (усі 4 сервери підхоплюються, далі `✔ connected`).
- **Реальний Jira JQL** — `project = WD AND status = BUGS ORDER BY created DESC` повертає 5 тікетів (WD-64…WD-68).
- **Чистота коміту** — `TASKS.md`, `.venv/`, `__pycache__/`, `.pytest_cache/` ігноруються git (`git check-ignore`, dry-run `git add`).
- **Авторизація remote-серверів** — GitHub PAT (через `${GITHUB_PAT}`) і Jira OAuth у живому клієнті.

### Виклики
- **GitHub OAuth не працює** — remote GitHub MCP не підтримує *dynamic client registration* у Claude Code (`Incompatible auth server…`). **Рішення:** авторизація через Personal Access Token у заголовку `Authorization: Bearer ${GITHUB_PAT}` (секрет передається env-змінною, у репо не комітиться).
- **GitHub HTTP 400** — `Authorization header is badly formatted`. **Причина:** змінна `GITHUB_PAT` не була задана в активному шеллі (`length: 0`). **Діагностика:** `echo ${#GITHUB_PAT}` + `curl` до `api.github.com/user`. **Рішення:** `export` у тому самому терміналі, з якого запускається `claude`.
- **Jira-проєкт «WEB» не існує** як ключ. Через `getVisibleJiraProjects` знайдено реальний — **`WD` (WEB Department)**; «баги» виявились **статус-колонкою `BUGS`**, а не типом issue Bug. Запит сформовано відповідно.
- **Atlassian SSE deprecated** — початковий endpoint `…/v1/sse` замінено на streamable HTTP `…/v1/mcp`.
- **Custom-сервер і venv** — `python3` у `.mcp.json` бачить `fastmcp` лише з активованим `.venv`; задокументовано в `HOWTORUN.md`.

---

## 📸 Скріншоти

Див. [`docs/screenshots/`](./docs/screenshots/):
- `github-mcp-result.png` — результат виклику GitHub MCP
- `filesystem-mcp-result.png` — результат виклику Filesystem MCP
- `jira-mcp-result.png` — запит *"last 5 bugs"* і відповідь (лише номери тікетів)
- `custom-mcp-read-tool-result.png` — виклик tool `read`

---

## ▶️ Як запустити

Див. [HOWTORUN.md](./HOWTORUN.md).

---

<div align="center">

*Виконано в межах курсу AI-Assisted Development.*

</div>
