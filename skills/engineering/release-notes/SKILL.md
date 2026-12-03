---
name: release-notes
description: Generate factual, plain-language GitHub/GitLab release notes without emoji spam, duplicate H1 headers, or marketing hype.
---

# Release Notes & Tagging Discipline

Use this skill when creating Git tags, publishing GitHub/GitLab releases, or writing changelogs.

## Hard Rules
1. **Zero Duplicate `<h1>` Headers**: GitHub/GitLab already render the release title as `<h1>`. Never repeat `# <Project> v<X.Y.Z>` inside the release body.
2. **Zero Decorative Emojis**: Keep headings and bullets plain (`### What's New`, `### Fixes`, `### Installation`).
3. **Fact-First Tone**: State exact component changes, metrics, limits, and user impact. Strip LLM excitement phrases (*"We are thrilled to announce"*, *"Рады представить"*).
4. **Bilingual Releases (`<details>`)**: For international OSS repos, start directly with `<details open><summary><b>English</b></summary>` followed by `<details><summary><b>Русский</b></summary>`, with zero text outside the `<details>` blocks.
5. **Encoding Safety**: Prepare multi-line markdown with backticks in a clean UTF-8 file before passing it to `gh release create -F` or REST APIs so shells do not strip backticks.

## Template (Bilingual OSS Release)

```markdown
<details open>
<summary><b>English</b></summary>

### What's New
- **<Component>**: <Exact change and why it matters>.

### Fixes
- **<Component>**: <What broke and how it is fixed>.

</details>

<details>
<summary><b>Русский</b></summary>

### Что нового
- **<Компонент>**: <Что изменилось и на что влияет>.

### Исправления
- **<Компонент>**: <Какой баг исправлен>.

</details>
```
