[English](README.md) | **Русский**

# Locus

Git-first Дворец Памяти (стартер-пак) для AI-агентов: Antigravity, Claude Code, OpenAI Codex, Cursor и Windsurf.

Клонируйте репозиторий, пройдите 2-минутное интервью с ассистентом, и агент получит постоянную память, детерминированный BM25-поиск, фиксацию уроков после поправок и проверку утечек секретов. Обычный Markdown, JSON и стандартная библиотека Python — без баз данных и фоновых служб.

> [!WARNING]
> Создайте свой репозиторий через **[Use this template](https://github.com/CogniDevs/locus/generate)** -> **Create a new repository (Private)** или клонируйте в новый **приватный** репозиторий, прежде чем добавлять туда рабочие заметки, проекты и личные правила. **Не нажимайте кнопку Fork** (форк публичного репозитория на GitHub нельзя переключить в Private).

---

## Структура (Дворец Памяти)

Locus делит базу знаний на изолированные слои (*Method of Loci*) вместо одного общего файла инструкций:

- **Комнаты (`hubs/`)**: маршрутизаторы по проектам и доменам. Агент открывает только нужную комнату, не нагружая контекст остальной базой.
- **Якоря (`knowledge/`)**: атомарные карточки (`cards/`, `gotchas/`, `patterns/`), связанные через `related`, `superseded_by` и триггеры `recall_when`, с индексом 1:1 в `knowledge/index.json`.
- **Коридор времени (`journal/`)**: подневные выжимки (`YYYY-MM/YYYY-MM-DD.md`) и месячные сводки (`SUMMARY.md`), доступные через `--timeline`.
- **Память (`memory/`)**: профиль, предпочтения и текущий фокус, заполняются через `/onboard` и обновляются при поправках (`Lesson Pass`).
- **Скиллы (`skills/`)**: готовые сценарии (`onboard`, `distill-session`, `preflight`, `code-review`, `diagnosing-bugs`, `git-discipline`, `release-notes`, `research`, `humanizer`), подгружаются только при вызове.
- **Маршрут входа (`AGENTS.md` + шимы)**: держит стартовый контекст компактным (`<= 200` строк) и направляет поиск через `scripts/search-kb.py`.

---

## Быстрый старт

1. **Создайте свой приватный репозиторий** (откройте **[Use this template](https://github.com/CogniDevs/locus/generate)** -> **Create a new repository (Private)** на GitHub и клонируйте его):
   ```bash
   git clone https://github.com/<your-username>/my-locus.git
   cd my-locus
   ```

2. **Проверьте скрипты** (Python 3.10+, без сторонних пакетов):
   ```bash
   python scripts/audit-kb.py --lint
   python scripts/search-kb.py "tiered review" --compact
   ```

3. **Пройдите настройку (около 2 минут)**:
   Откройте репозиторий в вашем AI-агенте (Antigravity, Claude Code, Codex, Cursor) и напишите:
   > `Onboard me and set up my Locus` (или: *«Познакомься со мной и настрой мой Локус»*)

   Агент запустит `skills/meta/onboard/SKILL.md`, задаст 5–6 коротких вопросов (язык, стек, формат коммитов, активные проекты) и сам заполнит `memory/user-profile.md`, `memory/user-preferences.md` и первую комнату в `hubs/`.

4. **Подключите глобально (по желанию)**:
   Предпросмотр и привязка этого Locus к `~/.gemini/GEMINI.md` и `~/.claude/CLAUDE.md` одной командой:
   ```bash
   python scripts/connect.py           # предпросмотр (dry-run)
   python scripts/connect.py --apply   # применить глобальную ссылку
   ```
   Рабочие репозитории при этом ничего не знают о `Locus` (**односторонняя видимость**). Живые примеры заполненной комнаты, карточки и записи журнала лежат в [`examples/`](./examples/README.md).

5. **Разговорные триггеры на каждый день** (без слэш-команд):
   - *«Зафиксируй итоги сессии в Локус»* — запишет решения, грабли и проверки в `journal/` и обновит `memory/active-focus.md`.
   - *«Запомни эти грабли»* — сохранит карточку в `knowledge/gotchas/` и обновит `knowledge/index.json`.
   - *«Поправь мои правила — так больше не делай»* — закрепит правило в `memory/user-preferences.md`.

---

## Встроенные скрипты

### `scripts/search-kb.py`
Детерминированный поиск Okapi BM25 по `knowledge`, `docs`, `skills`, `inbox` и `journal`:
```bash
python scripts/search-kb.py "<keywords>" --compact          # Шаг 1: 1-строчный индекс (минимум токенов)
python scripts/search-kb.py --timeline 2026-12-03         # Шаг 2: соседние дни в journal/
python scripts/search-kb.py "<keywords>" --scope knowledge --active-only --json
```

### `scripts/audit-kb.py`
Проверяет целостность базы и отлавливает раздувание контекста до коммита:
```bash
python scripts/audit-kb.py --lint
python scripts/audit-kb.py --strict
```
Проверяет паритет и связи `knowledge/index.json` (`related`, `superseded_by`, `pinned`, `stale`), тонкие шимы (`<= 8` строк), относительные Markdown-ссылки, лимиты размера (`AGENTS.md <= 200`, `SKILL.md <= 250`, карточки `<= 220`), старые заметки в `inbox/` и случайную утечку ключей (`audit_secrets`).

### `scripts/upgrade-locus.py`
Вытягивает обновления ядра (новые скрипты, тесты, встроенные скиллы) из `CogniDevs/locus`, не затрагивая ваши личные `memory/`, `journal/`, `hubs/`, `knowledge/` и `AGENTS.md`:
```bash
python scripts/upgrade-locus.py           # предпросмотр (dry-run)
python scripts/upgrade-locus.py --apply   # применить обновления ядра (создаёт .pre-upgrade.bak)
```

---

## Совместимость с агентами

| Агент / IDE | Входной шим | Примечание |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Субагенты (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` -> `AGENTS.md` | Нативный `@AGENTS.md`, `/compact` |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Указатель на `AGENTS.md` |
| **OpenAI Codex / CLI** | `AGENTS.md` | Нативная поддержка `AGENTS.md` |

---

## Источники вдохновения

- **The Home Repo Pattern** — **Matt Pocock** ([aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)): концепция отдельного Git-репозитория под инструкции и память агента.
- **Karpathy's LLM Wiki** (`Ingest / Query / Lint`) — поддержка базы знаний как живой вики.
- **A-MEM** (`arXiv:2502.12110`) и **SleepGate** (`arXiv:2603.14517`) — ассоциативные связи (`related`) и контроль устаревания (`superseded_by`, `stale`, `pinned`).
- **Anthropic Effective Context Engineering** — бюджет внимания и прогрессивная загрузка.

## Лицензия

MIT — см. [LICENSE](./LICENSE).
