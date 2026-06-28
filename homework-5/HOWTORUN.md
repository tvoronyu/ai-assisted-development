# ▶️ How to Run

Інструкція покриває: встановлення залежностей custom-сервера, його запуск, підключення MCP-конфігурації в Claude Code та використання/тестування tool `read`.

## 🔧 Вимоги

- **Python** ≥ 3.11 (для custom FastMCP-сервера)
- **Node.js** ≥ 18 (для `npx` Filesystem MCP)
- **Claude Code** (MCP-клієнт)
- Акаунти/доступ: GitHub (OAuth), Atlassian/Jira (OAuth, проєкт `WEB`)

---

## 📦 1. Встановлення залежностей (custom-сервер)

```bash
cd homeworks/homework-5/custom-mcp-server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Перевірка, що `fastmcp` присутній:

```bash
pip show fastmcp
```

---

## 🚀 2. Запуск custom-сервера

```bash
# з активованим .venv, у директорії custom-mcp-server
python3 server.py
```

Сервер стартує на stdio-транспорті (для підключення до Claude Code). Для ручної інспекції можна скористатися:

```bash
fastmcp inspect server.py
```

---

## 🔌 3. Підключення MCP-конфігурації

Сервери описані в [`.mcp.json`](./.mcp.json) (project scope). Запусти Claude Code з директорії `homework-5/`, щоб конфіг підхопився:

```bash
cd homeworks/homework-5
claude            # підхопить ./.mcp.json
claude mcp list   # перевірити статус серверів
```

### Реєстрація серверів вручну (альтернатива)

```bash
# GitHub (remote, PAT через заголовок Authorization)
claude mcp add --transport http github https://api.githubcopilot.com/mcp/ \
  --header "Authorization: Bearer ${GITHUB_PAT}"

# Filesystem (local, stdio)
claude mcp add filesystem -- npx -y @modelcontextprotocol/server-filesystem /Users/taras/MyProjects/AI-Assisted

# Jira (Atlassian remote, streamable HTTP)
claude mcp add --transport http jira https://mcp.atlassian.com/v1/mcp

# Custom lorem-ipsum (local, stdio)
claude mcp add lorem-ipsum -- python3 custom-mcp-server/server.py
```

### Авторизація remote-серверів

- **Jira** — у Claude Code виконай `/mcp` і пройди OAuth у браузері (Atlassian → Accept).
- **GitHub** — використовує **Personal Access Token**: remote GitHub MCP не підтримує OAuth dynamic client registration у Claude Code (помилка *"Incompatible auth server: does not support dynamic client registration"*). Створи fine-grained PAT з read-доступом до репозиторію і експортуй його перед запуском Claude Code:
  ```bash
  export GITHUB_PAT=github_pat_xxx   # НЕ комітити! .mcp.json підставляє ${GITHUB_PAT}
  ```

---

## 🧪 4. Тестування

### Автоматичні тести (pytest)

```bash
cd homeworks/homework-5/custom-mcp-server
source .venv/bin/activate
pytest -v
```

### Використання tool `read`

У Claude Code (після підключення `lorem-ipsum`):

```
Use the lorem-ipsum read tool to return 10 words.
```

Очікувано: повертає перші 10 слів з `lorem-ipsum.md`. Без параметра — 30 слів (дефолт).

Перевірка resource напряму:

```
Read the resource lorem://ipsum/15
```

---

## 🛑 Зупинка

`Ctrl+C` у терміналі запуску сервера; вихід з Claude Code — `/exit`.
