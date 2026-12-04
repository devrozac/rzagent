"""Exige uma entrada em [Unreleased] no CHANGELOG de cada plugin que o diff altera.

Exceção: o PR de release, que sobe a versão do `plugin.json` e move o [Unreleased] para a
seção `## [X.Y.Z]` da versão nova. Aí o [Unreleased] vazio é o esperado.

Uso: python scripts/check_changelog.py --base origin/main
Compara o HEAD com o merge-base da base. Arquivos de resultado de eval (`evals/**/results*`)
não contam como mudança. Só stdlib, Python >= 3.11.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORED = re.compile(r"/evals/(?:.*/)?results[^/]*/")
UNRELEASED = re.compile(r"^## \[Unreleased\][^\n]*\n(.*?)(?=^## \[|\Z)", re.M | re.S)


def changed_files(base: str) -> list[str]:
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8", check=True)
    return [line for line in out.stdout.splitlines() if line]


def plugin_version(plugin: str, ref: str | None = None) -> str | None:
    path = f"plugins/{plugin}/.claude-plugin/plugin.json"
    if ref is None:
        raw = (ROOT / path).read_text(encoding="utf-8") if (ROOT / path).exists() else ""
    else:
        out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", check=False)
        raw = out.stdout if out.returncode == 0 else ""
    return json.loads(raw).get("version") if raw else None


def is_release(plugin: str, base: str, changelog_text: str) -> bool:
    """O PR sobe a versão e o CHANGELOG já tem a seção dela."""
    version = plugin_version(plugin)
    if not version or version == plugin_version(plugin, base):
        return False
    return re.search(rf"^## \[{re.escape(version)}\]", changelog_text, re.M) is not None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True, help="ref da base do PR, ex.: origin/main")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    plugins = sorted({f.split("/")[1] for f in changed_files(args.base)
                      if f.startswith("plugins/") and f.count("/") >= 2 and not IGNORED.search(f)})
    errors = []
    for plugin in plugins:
        changelog = ROOT / "plugins" / plugin / "CHANGELOG.md"
        text = changelog.read_text(encoding="utf-8") if changelog.exists() else ""
        m = UNRELEASED.search(text)
        if (not m or not m.group(1).strip()) and not is_release(plugin, args.base, text):
            errors.append(f"plugins/{plugin}/CHANGELOG.md: o PR muda plugins/{plugin}/, mas [Unreleased] está vazio")

    if errors:
        print("CHANGELOG sem entrada:", *(f"  - {e}" for e in errors), sep="\n", file=sys.stderr)
        return 1
    print("CHANGELOG ok:", ", ".join(plugins) if plugins else "nenhum plugin alterado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
