"""Confere se as versões de cada plugin do marketplace concordam entre si.

Para cada plugin do `.claude-plugin/marketplace.json`, a versão da entrada do marketplace,
a do `plugin.json` e o `metadata.version` de cada `skills/*/SKILL.md` devem ser iguais.
Para cada `mcp/*/pyproject.toml`, a versão deve ser igual ao `__version__` do pacote
(o servidor tem versão própria: só sobe quando ele muda).

Uso: python scripts/check_versions.py [--release <plugin>]
Com --release, também exige a seção `## [X.Y.Z]` no CHANGELOG do plugin e imprime a versão.
Só stdlib, Python >= 3.11.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTMATTER_VERSION = re.compile(r"^metadata:\s*\n(?:[ \t]+.*\n)*?[ \t]+version:\s*['\"]?([^'\"\s]+)", re.M)
INIT_VERSION = re.compile(r"^__version__\s*=\s*['\"]([^'\"]+)['\"]", re.M)


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def skill_version(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if not text.startswith("---") or len(parts) < 3:
        return None
    m = FRONTMATTER_VERSION.search(parts[1].lstrip("\n") + "\n")
    return m.group(1) if m else None


def check_plugin(entry: dict, errors: list[str]) -> tuple[Path, str]:
    name, expected = entry["name"], entry.get("version")
    plugin_dir = (ROOT / entry["source"]).resolve()
    if not expected:
        errors.append(f".claude-plugin/marketplace.json: entrada '{name}' sem version")
        return plugin_dir, ""

    manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    found = json.loads(manifest.read_text(encoding="utf-8")).get("version")
    if found != expected:
        errors.append(f"{rel(manifest)}: version {found!r}, esperado {expected!r} (marketplace)")

    for skill in sorted(plugin_dir.glob("skills/*/SKILL.md")):
        found = skill_version(skill)
        if found != expected:
            errors.append(f"{rel(skill)}: metadata.version {found!r}, esperado {expected!r} (marketplace)")

    for pyproject in sorted(plugin_dir.glob("mcp/*/pyproject.toml")):
        server_version = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]
        inits = sorted(pyproject.parent.glob("src/*/__init__.py"))
        if not inits:
            errors.append(f"{rel(pyproject.parent)}: nenhum src/*/__init__.py com __version__")
        for init in inits:
            m = INIT_VERSION.search(init.read_text(encoding="utf-8"))
            found = m.group(1) if m else None
            if found != server_version:
                errors.append(f"{rel(init)}: __version__ {found!r}, esperado {server_version!r} ({rel(pyproject)})")
    return plugin_dir, expected


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", metavar="PLUGIN", help="exige a seção da versão no CHANGELOG do plugin")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    plugins = {e["name"]: check_plugin(e, errors) for e in marketplace["plugins"]}

    if args.release:
        if args.release not in plugins:
            errors.append(f"plugin '{args.release}' não está no marketplace ({', '.join(plugins)})")
        else:
            plugin_dir, version = plugins[args.release]
            changelog = plugin_dir / "CHANGELOG.md"
            text = changelog.read_text(encoding="utf-8") if changelog.exists() else ""
            if not re.search(rf"^## \[{re.escape(version)}\]", text, re.M):
                errors.append(f"{rel(changelog)}: falta a seção '## [{version}]' (mova o [Unreleased] para ela)")

    if errors:
        print("Versões divergentes:", *(f"  - {e}" for e in errors), sep="\n", file=sys.stderr)
        return 1
    if args.release:
        print(plugins[args.release][1])
    else:
        print("Versões ok:", ", ".join(f"{n} {v}" for n, (_, v) in plugins.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
