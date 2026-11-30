"""Roda os cenários da baseline SEM os artefatos do plugin.

Isolamento: pasta de trabalho vazia, nenhuma skill (--disable-slash-commands),
nenhum MCP (--strict-mcp-config com config vazia). O prompt vai por stdin
porque o shim claude.cmd do Windows corta argumentos com quebra de linha. Ferramentas que pedem
permissão ficam negadas no modo -p, então tentativas de curl/WebFetch aparecem
no transcript como negadas, sem efeito colateral.

Uso: python run_baseline.py [--models opus,sonnet,haiku] [--only ID,ID] [--jobs N]
Saída: results/<modelo>/<cenario>.json (resposta final, tools tentadas, custo).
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
CLAUDE = shutil.which("claude") or "claude"


def run_one(model_key: str, scenario: dict) -> str:
    out = HERE / "results" / model_key / f"{scenario['id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        CLAUDE, "-p",
        "--model", MODELS[model_key],
        "--disable-slash-commands",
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
    args = ap.parse_args()

    scenarios = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        scenarios = [s for s in scenarios if s["id"] in wanted]
    jobs = [(m, s) for m in args.models.split(",") for s in scenarios]

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for line in pool.map(lambda j: run_one(*j), jobs):
            print(line, flush=True)


if __name__ == "__main__":
    sys.exit(main())
