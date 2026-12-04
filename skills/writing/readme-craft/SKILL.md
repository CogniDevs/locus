---
name: readme-craft
description: Design and write GitHub README files tailored to project type (CLI/devtool, Desktop GUI app, Framework/Platform, or Minimal) using GFM/HTML showcase patterns without bloat or AI fluff.
---

# Readme Craft — Structured GitHub README Design

Use when creating, redesigning, or polishing a repository `README.md` (and optional `README.ru.md` mirror).

## 1. Choose the Format Archetype
Pick **one** layout matching the project before writing:

| Archetype | Best For | Key Visual Elements |
| :--- | :--- | :--- |
| **CLI / DevTool** | CLIs, libraries, scripts (`uv`, `mise`, `locus`) | Centered or plain header, `•` nav bar, 3-step Quick Start, command table, optional `demo.gif` |
| **Desktop / GUI App** | Windows/macOS apps (`Parabolic`, Tauri, Wails) | Centered hero (`<div align="center">`), `for-the-badge` Download button, dark/light `<picture>` screenshot, feature grid |
| **Platform / AI Agent** | Services, routers, agents (`OpenHands`, `supabase`) | Architecture `mermaid` diagram or `- [x]` feature checklist, `demo.gif`, alerts, Quick Start |
| **Portal / Docs-First** | Projects with external docs (`zed`, `vite`, `shadcn/ui`) | Ultra-lean (`<= 100` lines): hero/banner, 1-paragraph pitch, links to Docs/Download/Contributing |
| **Minimal / Internal** | Small utilities, personal tools | Plain H1, what it does, run command, license (no badges or hero blocks) |

## 2. GFM & HTML Building Blocks

### Centered Hero Header + Nav Bar (Desktop / CLI / Platform)
Use `style="border-bottom: none"` on `<h1>` to suppress GitHub's default underline inside hero blocks, and a `•`-separated nav line for long READMEs:
```html
<div align="center">
  <img src="./.github/assets/logo.png" width="96" alt="Project logo" />
  <h1 style="border-bottom: none">Project Name</h1>
  <p>Concrete one-sentence value proposition.</p>
  <p>
    <a href="#quick-start">Quick Start</a> •
    <a href="#features">Features</a> •
    <a href="./docs/INDEX.md">Docs</a>
  </p>
</div>
```

### Action Buttons & Status Badges (`shields.io`)
Use `style=for-the-badge` for primary CTA buttons (Download, Docs, Releases) and `flat-square` for metadata:
```markdown
[![Download](https://img.shields.io/badge/Download-Latest-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/<org>/<repo>/releases/latest)
[![License](https://img.shields.io/github/license/<org>/<repo>?style=for-the-badge)](./LICENSE)
```

### Theme-Aware Screenshots (`<picture>`)
Serve matching light/dark screenshots without bloating Git (upload assets via GitHub Issue drag-and-drop CDN links `https://github.com/user-attachments/assets/...` or keep compressed PNG/WebP in `.github/assets/`):
```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./.github/assets/preview-dark.png">
  <img src="./.github/assets/preview-light.png" alt="Application preview" width="760">
</picture>
```

### Progressive Disclosure & Callouts
- **Inline Demo (`demo.gif` / `<video>`)**: Place a short terminal/UI recording right below the pitch for CLI tools and AI agents (proven pattern in `claude-code`, `mise`, `supabase`).
- **Checklist Feature Matrix**: Use `- [x] Capability — [Docs](url)` for platform roadmaps (`supabase` style).
- **Spoilers (`<details>`)**: Hide long installation matrices, keybinding tables, or secondary screenshots inside `<details><summary>...</summary>...</details>`.
- **GitHub Alerts**: Use `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]` sparingly (never stack consecutively).
- **Architecture Diagrams (`mermaid`) — Use Sparingly**: Add ```` ```mermaid ```` (`flowchart LR/TD`, `sequenceDiagram`) **only** for multi-component routers, bridges, or network protocols where a diagram replaces a paragraph of prose. **Skip** diagrams for simple CLIs, starter packs, or single-app layouts already clear from bullet lists.
- **2–3 Column Grids**: Use Markdown tables or `<table>` with `<img>` cells for side-by-side screenshots.

## 3. Quality Guardrails
1. **Present-State Only (No Dev Archaeology)**: Describe what the current codebase does *now*. Omit historical migration notes, deprecated subsystems, or internal excuses; always link mentioned sibling repos explicitly.
2. **Truthfulness**: Only document commands, flags, paths, and features verified in the current repository.
3. **Zero-Emoji & Low Noise**: Rely on typography, max 2–4 meaningful badges, and clean spacing (unless the repo explicitly uses emojis).
4. **No AI Fluff**: Run copy through [`humanizer`](../humanizer/SKILL.md) principles — cut *"revolutionary, seamless, game-changer, empowers"*.
5. **Bilingual Sync**: If maintaining `README.md` + `README.ru.md`, keep a top language switcher (`**English** | [Русский](README.ru.md)`) and matching section structure. UI screenshots must match the language of that README file (e.g., do not embed non-English UI screenshots inside an English `README.md`).
6. **Link Check**: Verify all relative links (`./...`) and image paths resolve cleanly before committing.
