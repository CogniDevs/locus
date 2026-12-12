[English](README.md) | **Русский**

<div align="center">
  <h1 style="border-bottom: none">Locus</h1>
  <p>Git-first Дворец Памяти (стартер-пак) для AI-агентов: Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI и Windsurf.</p>
  <p>
    <a href="https://github.com/CogniDevs/locus/generate"><img src="https://img.shields.io/badge/Use_This_Template-Private_Repo-2ea44f?style=for-the-badge&logo=github" alt="Use this template" /></a>
    <a href="#быстрый-старт"><img src="https://img.shields.io/badge/Быстрый_старт-2_мин-0969da?style=for-the-badge" alt="Быстрый старт" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/github/license/CogniDevs/locus?style=for-the-badge" alt="MIT License" /></a>
  </p>
  <p>
    <a href="#структура-дворец-памяти">Структура</a> •
    <a href="#быстрый-старт">Быстрый старт</a> •
    <a href="#встроенные-скрипты">Скрипты</a> •
    <a href="#совместимость-с-агентами">Агенты</a>
  </p>
</div>

Клонируйте репозиторий, пройдите 2-минутное интервью с ассистентом, и агент получит постоянную память, детерминированный BM25-поиск, фиксацию уроков после поправок и проверку утечек секретов. Обычный Markdown, JSON и стандартная библиотека Python — без баз данных и фоновых служб.

> [!WARNING]
> Создайте свой репозиторий через **[Use this template](https://github.com/CogniDevs/locus/generate)** -> **Create a new repository (Private)** или клонируйте в новый **приватный** репозиторий, прежде чем добавлять туда рабочие заметки, проекты и личные правила. **Не нажимайте кнопку Fork** (форк публичного репозитория на GitHub нельзя переключить в Private).

---

## Структура (Дворец Памяти)

Locus делит базу знаний на изолированные слои (*Method of Loci*) вместо одного общего файла инструкций:

- [Проверка агентов](./evals/README.md) — 12 сценариев и утилита на Python для сравнения правил и навыков в разных клиентах.
- **Комнаты (`hubs/`)**: маршрутизаторы по проектам и доменам. Агент открывает только нужную комнату, не нагружая контекст остальной базой.
- **Якоря (`knowledge/`)**: атомарные карточки (`cards/`, `gotchas/`, `patterns/`), связанные через `related`, `superseded_by` и триггеры `recall_when`, с индексом 1:1 в `knowledge/index.json`.
- **Коридор времени (`journal/`)**: подневные выжимки (`YYYY-MM/YYYY-MM-DD.md`) и месячные сводки (`SUMMARY.md`), доступные через `--timeline`.
- **Память (`memory/`)**: профиль, предпочтения и текущий фокус, заполняются через `/onboard` и обновляются при поправках (`Lesson Pass`).
- **Скиллы (`skills/`)**: готовые сценарии (`onboard`, `distill-session`, `skill-craft`, `preflight`, `code-review`, `diagnosing-bugs`, `git-discipline`, `release-notes`, `research`, `humanizer`, `readme-craft`), подгружаются только при вызове (ограничение скоупа по харнесам см. в [docs/on-demand-skills.md](./docs/on-demand-skills.md)).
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
   Откройте репозиторий в вашем AI-агенте (Antigravity, Claude Code, Codex, Cursor, Gemini CLI) и напишите:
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

### Обновление из исходного шаблона
Вместо слепой перезаписи файлов скриптом достаточно попросить агента на обычном языке: посмотри обновления в `https://github.com/CogniDevs/locus` (или локальной копии шаблона) и аккуратно перенеси только нужные фишки и скрипты, не затирая твои `memory/`, `hubs/` и кастомизированные скиллы.

### `scripts/grade-task.py`
Детерминированный 4-уровневый роутер сложности и доменов (`C / B / A / S` для `code`, `research`, `infra`, `docs`) с коэффициентом контекста (`personal`, `oss`, `work`). Выдаёт формальный бейдж для отчётов (`[A | code]`, `[S | code,infra]`) и нужные этапы проверки:
```bash
python scripts/grade-task.py --kind code,infra --scope 2 --risk 2 --novelty 1 --ambiguity 1 --context work
```

<details>
<summary>Как устроен 4-уровневый грейдинг и доменные профили (нажмите, чтобы раскрыть)</summary>

Тривиальные правки (`C`) и простой read-only поиск пропускают скрипт напрямую (~80% рутины). Для остальных задач `grade-task.py` подбирает шаги по матрице `(Домен × Профиль)` и поддерживает гибридные задачи (`--kind code,infra`):

| Score | Бейдж | Профиль | `code` | `research` | `infra` | `docs` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `<= 2.20` | `C` | **Micro** | Правка (`Tier 0/1`) | Точечный `rg` / `search-kb` | Линт синтаксиса | Правка + проверка ссылок |
| `2.21–4.50` | `B` | **Standard** | Steps 2 & 4 (`Tester`) | Вопросы + 2+ источника | План отката + `--dry-run` | План + `Two-Pass` |
| `4.51–7.50` | `A` | **Complex** | Полный `preflight` + `Tier 2` | Параллельные ридеры + аудит фактов | Pre-Mortem + `--dry-run` + ревью | Первоисточники + аудит ссылок |
| `> 7.50` | `S` | **High-Stakes** | План + PoC + `worktree` + `Tier 2` | Бриф + `Red-Team + Judge` | Бэкап + staged rollout + `Red-Team` | Структура + `Red-Team + Judge` |

</details>

<details>
<summary>Встроенные практики качества (Red-Team, Phase Tooling Check)</summary>

- **Adversarial Red-Team + Judge** ([`knowledge/patterns/tiered-review-gates.md`](./knowledge/patterns/tiered-review-gates.md)): для сложной архитектуры, исследований и текстов без автотестов запускаются 2–4 ортогональных критика в свежем контексте (`<= 5` замечаний каждый со ссылками `file:line`), а свежий **Судья** отсеивает шум (`1 Cycle + Delta Rule`).
- **Phase Tooling Check** ([`knowledge/patterns/task-grading-and-tooling.md`](./knowledge/patterns/task-grading-and-tooling.md)): перед финализацией плана (`Standard`+ или `Novelty >= 2`) проверить локальные CLI (`Get-Command` / `command -v`), манифесты/MCP для библиотек и серверов, и выбрать fallback, если инструмента нет.

</details>

---

## Совместимость с агентами

| Агент / IDE | Входной шим | Примечание |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Субагенты (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` -> `AGENTS.md` | Нативный `@AGENTS.md`, `/compact` |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Указатель на `AGENTS.md` |
| **OpenAI Codex / CLI** | `AGENTS.md` | Нативная поддержка `AGENTS.md` |
| **Gemini CLI** | `GEMINI.md` / `AGENTS.md` | `.agents/skills/`, `.gemini/settings.json` |

---

## Источники вдохновения

- **The Home Repo Pattern** — **Matt Pocock** ([aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)): концепция отдельного Git-репозитория под инструкции и память агента.
- **Karpathy's LLM Wiki** (`Ingest / Query / Lint`) — поддержка базы знаний как живой вики.
- **A-MEM** (`arXiv:2502.12110`) и **SleepGate** (`arXiv:2603.14517`) — ассоциативные связи (`related`) и контроль устаревания (`superseded_by`, `stale`, `pinned`).
- **Anthropic Effective Context Engineering** — бюджет внимания и прогрессивная загрузка.

## Лицензия

MIT — см. [LICENSE](./LICENSE).
