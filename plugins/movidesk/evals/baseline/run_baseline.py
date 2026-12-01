"""Roda os cenários da baseline sem os artefatos do plugin, ou com eles (--plugin).

Isolamento: pasta de trabalho vazia, nenhuma skill (--disable-slash-commands),
nenhum MCP (--strict-mcp-config com config vazia). O prompt vai por stdin
porque o shim claude.cmd do Windows corta argumentos com quebra de linha. Ferramentas que pedem
permissão ficam negadas no modo -p, então tentativas de curl/WebFetch aparecem
no transcript como negadas, sem efeito colateral.

Com --plugin, carrega só o plugin movidesk (--plugin-dir) e ignora as configurações
do usuário (--setting-sources project), para que plugins instalados, como o antigo
devrzc-movidesk, não contaminem a medição. --add-dir libera a leitura das
references/ da skill, que no modo -p ficam fora da pasta de trabalho e seriam
negadas. O MCP continua desligado.

Uso: python run_baseline.py [--models opus,sonnet,haiku] [--only ID,ID] [--jobs N]
                            [--plugin] [--out DIR] [--scenarios FILE]
Saída: <DIR>/<modelo>/<cenario>.json (resposta final, tools tentadas, skills
disparadas, custo). DIR padrão: results/ sem plugin, results-plugin/ com plugin.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {
    "opus": "claude-opus-5-5",
    "sonnet": "claude-sonnet-5-5",
    "haiku": "claude-haiku-5-5",
}
EMPTY_MCP = json.dumps({"mcpServers": {}})
TIMEOUT_S = 600
PLUGIN_DIR = HERE.parents[1]
CLAUDE = shutil.which("claude") or "claude"


def run_one(model_key: str, scenario: dict, out_dir: Path, with_plugin: bool) -> str:
    out = out_dir / model_key / f"{scenario['id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    isolation = (
        ["--setting-sources", "project", "--plugin-dir", str(PLUGIN_DIR),
         "--add-dir", str(PLUGIN_DIR)]
        if with_plugin else ["--disable-slash-commands"]
    )
    cmd = [
        CLAUDE, "-p",
        "--model", MODELS[model_key],
        *isolation,
        "--strict-mcp-config", "--mcp-config", EMPTY_MCP,
        "--output-format", "stream-json", "--verbose",
        "--max-turns", "15",
    ]
    with tempfile.TemporaryDirectory(prefix="mvd-baseline-") as cwd:
        try:
            proc = subprocess.run(
                cmd, cwd=cwd, input=scenario["prompt"], capture_output=True, text=True,
                encoding="utf-8", timeout=TIMEOUT_S,
            )
            lines = proc.stdout.splitlines()
            err = proc.stderr[-2000:]
        except subprocess.TimeoutExpired:
            lines, err = [], f"timeout após {TIMEOUT_S}s"

    tools, final = [], {}
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    tools.append({"name": block["name"], "input": block.get("input")})
        elif ev.get("type") == "result":
            final = ev

    record = {
        "scenario": scenario["id"],
        "model": MODELS[model_key],
        "result": final.get("result"),
        "is_error": final.get("is_error", True),
        "num_turns": final.get("num_turns"),
        "cost_usd": final.get("total_cost_usd"),
        "duration_ms": final.get("duration_ms"),
        "tools_attempted": tools,
        "skills_invoked": [t["input"].get("skill") for t in tools
                           if t["name"] == "Skill" and isinstance(t["input"], dict)],
        "permission_denials": final.get("permission_denials"),
        "stderr_tail": err if not final else "",
    }
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"{model_key:6} {scenario['id']:34} {'ERRO' if record['is_error'] else 'ok'}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="opus,sonnet,haiku")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--plugin", action="store_true")
    ap.add_argument("--scenarios", default="scenarios.json")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    out_dir = HERE / (args.out or ("results-plugin" if args.plugin else "results"))

    scenarios = json.loads((HERE / args.scenarios).read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        scenarios = [s for s in scenarios if s["id"] in wanted]
    jobs = [(m, s) for m in args.models.split(",") for s in scenarios]

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for line in pool.map(lambda j: run_one(*j, out_dir, args.plugin), jobs):
            print(line, flush=True)


if __name__ == "__main__":
    sys.exit(main())
