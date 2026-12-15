"""One-level activity spaces. No implicit activation or persistent session state."""
import json
import re
import stat
from pathlib import Path

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def checked(path: Path) -> Path:
    # Also reject Windows junctions on Python versions without is_junction.
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("linked palace paths are not allowed")
    return path


def check_tree(path: Path):
    if checked(path).is_dir():
        for child in path.iterdir():
            check_tree(child)


def core_names(root):
    names = set()
    for file in (root / "skills").rglob("SKILL.md"):
        text = file.read_text(encoding="utf-8")
        match = re.search(r"^name:\s*(.+)$", text, re.M)
        name = match.group(1).strip().strip("'\"") if match else file.parent.name
        if name.casefold() in names:
            raise ValueError("duplicate core skill")
        names.add(name.casefold())
    return names


def load(root: Path, key: str):
    if not SLUG.fullmatch(key) or key == "core":
        raise ValueError("invalid palace id")
    base = checked(checked(root / "palaces") / key)
    manifest = checked(base / "palace.json")
    if not checked(base / "INDEX.md").is_file():
        raise ValueError("missing palace index")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or type(data.get("version")) is not int
            or data["version"] != 1 or data.get("id") != key
            or set(data) - {"id", "version", "summary", "aliases", "uses"}):
        raise ValueError("invalid palace manifest or version")
    aliases = data.get("aliases", [])
    if not isinstance(aliases, list) or not all(
        isinstance(s, str) and 0 < len(s.strip()) <= 180 and "\n" not in s
        for s in [data.get("summary"), *aliases]
    ):
        raise ValueError("invalid summary or aliases")
    skills = base / "skills"
    local = {}
    shared = core_names(root)
    if skills.exists() or skills.is_symlink():
        for folder in sorted(checked(skills).iterdir()):
            name = folder.name
            if not SLUG.fullmatch(name) or not name.startswith(key + "-") or name in shared:
                raise ValueError("invalid or conflicting local skill name")
            file = checked(checked(folder) / "SKILL.md")
            head = file.read_text(encoding="utf-8").split("\n---", 1)[0]
            if not head.startswith("---\n") or f"name: {name}" not in head.splitlines():
                raise ValueError("local skill name must match its directory")
            local[name] = file
    uses = data.get("uses", {})
    if not isinstance(uses, dict):
        raise ValueError("invalid uses")
    for name, refs in uses.items():
        if name not in local or not isinstance(refs, list) or any(
            not isinstance(ref, str) or not ref.startswith("core/") or ref[5:] not in shared
            for ref in refs
        ):
            raise ValueError("only existing core skills can be dependencies")
    return data, list(local.values())


def audit_tree(root):
    folder = root / "palaces"
    if not folder.exists() and not folder.is_symlink():
        return []
    errors = []
    seen = set()
    check_tree(folder)
    for base in sorted(folder.iterdir()):
        try:
            _, files = load(root, base.name)
            if set(base.rglob("SKILL.md")) != set(files):
                raise ValueError("unexpected nested skill")
            for file in files:
                if file.parent.name in seen:
                    raise ValueError("duplicate palace skill")
                seen.add(file.parent.name)
        except (ValueError, OSError) as exc:
            errors.append(f"{base.name}: {exc}")
    return errors
