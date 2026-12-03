[English](README.md) | **Русский**

# Locus

Переносимый Git-first **Дворец Памяти** для AI-агентов (Antigravity, Claude Code, OpenAI Codex, Cursor, Windsurf).

Клонируйте этот репозиторий один раз, пройдите 2-минутное интервью с вашим AI-ассистентом — и обычная модель без памяти превратится в постоянного инженерного напарника со структурированным контекстом, детерминированным BM25-поиском, циклом самообучения и защитой от утечки секретов.

Ноль внешних баз данных, ноль фоновых демонов, ноль привязки к одному инструменту — чистый Markdown, JSON и стандартная библиотека Python.

---

## Архитектура Дворца Памяти

Вместо того чтобы сваливать всё в один раздутый промпт или завязываться на локальные БД, которые теряются при смене компьютера, **Locus** устроен как Дворец Памяти (*Method of Loci*):

- **Комнаты (`hubs/`)**: изолированные маршрутизаторы по проектам и доменам. Агент заходит только в нужную комнату, не нагружая контекст остальной базой.
- **Локусы / Якоря (`knowledge/`)**: атомарные карточки (`cards/`, `gotchas/`, `patterns/`), связанные через `related`, `superseded_by` и триггеры `recall_when`, с 1:1 индексом в `knowledge/index.json`.
- **Коридор времени (`journal/`)**: подневные выжимки сессий (`YYYY-MM/YYYY-MM-DD.md`) и месячные сводки (`SUMMARY.md`), доступные через `--timeline`.
- **Личная память (`memory/`)**: профиль пользователя, предпочтения и текущий фокус — заполняются через `/onboard` и обновляются по мере работы (`Lesson Pass`).
- **Скиллы-плейбуки (`skills/`)**: переиспользуемые инженерные и текстовые процессы (`onboard`, `distill-session`, `preflight`, `code-review`, `diagnosing-bugs`, `research`, `git-discipline`, `humanizer`), подгружаемые только по мере необходимости.
- **Маршрут входа (`AGENTS.md` + тонкие шимы)**: удерживает стартовый контекст компактным (`<= 200` строк) и направляет поиск через `scripts/search-kb.py`.

---

## Быстрый старт

1. **Клонируйте шаблон** в свой **приватный** репозиторий:
   ```bash
   git clone https://github.com/CogniDevs/locus.git my-locus
   cd my-locus
   ```
   *(Убедитесь, что ваш личный форк или копия **приватные**, прежде чем добавлять туда рабочие заметки и личные правила.)*

2. **Проверьте движок** (Python 3.10+, без сторонних пакетов):
   ```bash
   python scripts/audit-kb.py --lint
   python scripts/search-kb.py "tiered review" --compact
   ```

3. **Настройте свой Locus (за 2 минуты)**:
   Откройте репозиторий в вашем AI-агенте (Antigravity, Claude Code, Codex, Cursor) и напишите:
   > `Onboard me and set up my Locus` (или: *«Познакомься со мной и настрой мой Локус»*)

   Агент запустит `skills/meta/onboard/SKILL.md`, задаст несколько коротких вопросов (язык, стек, стиль коммитов, активные проекты) и сам заполнит `memory/user-profile.md`, `memory/user-preferences.md` и первую комнату в `hubs/`.

4. **Подключите глобально (опционально)**:
   Укажите путь к вашему локальному `Locus` в глобальных инструкциях агента (например, `~/.gemini/GEMINI.md` или `~/.claude/CLAUDE.md`), чтобы любой внешний проект мог пассивно обращаться к `scripts/search-kb.py`, сохраняя **одностороннюю видимость** (рабочие репозитории никогда не ссылаются на `Locus`).

---

## Встроенные инструменты

### `scripts/search-kb.py`
Детерминированный поиск Okapi BM25 по `knowledge`, `docs`, `skills`, `inbox` и `journal` с 3-шаговой экономией токенов:
```bash
python scripts/search-kb.py "<keywords>" --compact          # Шаг 1: 1-строчный индекс (минимум токенов)
python scripts/search-kb.py --timeline 2026-12-03         # Шаг 2: хронология соседних дней в journal/
python scripts/search-kb.py "<keywords>" --scope knowledge --active-only --json
```

### `scripts/audit-kb.py`
Проверяет гигиену репозитория и защищает от деградации контекста:
```bash
python scripts/audit-kb.py --lint
python scripts/audit-kb.py --strict
```
Проверяет паритет и граф ссылок в `knowledge/index.json` (`related`, `superseded_by`, `pinned`, `stale`), тонкие шимы (`<= 8` строк), относительные Markdown-ссылки, лимиты размера (`AGENTS.md <= 200`, `SKILL.md <= 250`, карточки `<= 220`), устаревшие заметки в `inbox/` и случайную утечку секретов/ключей (`audit_secrets`).

---

## Совместимость с агентами

| Агент / IDE | Входной шим | Примечание |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Субагенты (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` -> `AGENTS.md` | Нативный `@AGENTS.md`, `/compact` |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Указатель на `AGENTS.md` |
| **OpenAI Codex / CLI** | `AGENTS.md` | Нативная поддержка `AGENTS.md` |

---

## Источники вдохновения и благодарности

- **The Home Repo Pattern** — **Matt Pocock** ([aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)): базовая идея выделить для AI-агента отдельный Git-репозиторий как постоянный командный центр и память.
- **Karpathy's LLM Wiki** (`Ingest / Query / Lint`) — подход к базе знаний как к поддерживаемой вики, а не write-only свалке.
- **A-MEM** (`arXiv:2502.12110`) и **SleepGate** (`arXiv:2603.14517`) — ассоциативные связи между карточками (`related`) и контроль устаревания (`superseded_by`, `stale`, `pinned`).
- **Anthropic Effective Context Engineering** — строгий бюджет внимания и прогрессивная загрузка контекста.

## Лицензия

MIT — см. [LICENSE](./LICENSE).
