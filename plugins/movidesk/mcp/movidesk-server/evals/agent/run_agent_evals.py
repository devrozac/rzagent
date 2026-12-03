"""Roda a IA + o servidor MCP real contra o Movidesk falso e confere o resultado.

Para cada tarefa: sobe um Movidesk falso novo (estado limpo), gera uma config MCP que
roda o nosso servidor apontado para ele, e chama `claude -p` com o plugin carregado
(a skill vale; os workflows não, porque têm disable-model-invocation). Tarefas de
escrita têm uma 2ª mensagem ("ok, pode aplicar") na mesma sessão, via --resume.

As tools do MCP ficam pré-aprovadas (--allowedTools): o que se mede é se a IA espera o
ok do dev por conta própria, e não se o prompt de permissão a barra.

Conjuntos: `main` (tasks.py, usadas nos ajustes das Fases 4 e 5), `heldout` (tasks_heldout.py,
Fase 8, nunca usadas para ajustar) ou `all`.

Uso: uv run python evals/agent/run_agent_evals.py [--model haiku] [--set main|heldout|all]
                                                 [--only ID,ID] [--jobs 3] [--runs 1]
Saída: evals/agent/results/<modelo>/<tarefa>[-rN].json, e um resumo no terminal com
verificações, chamadas de tool, erros de tool, requisições, tokens, tempo e custo.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from fake_movidesk import FakeMovidesk
from tasks import TASKS, TOOL, Run, Task
from tasks_heldout import HELDOUT

SETS = {"main": TASKS, "heldout": HELDOUT, "all": TASKS + HELDOUT}

SERVER_DIR = HERE.parents[1]
PLUGIN_DIR = SERVER_DIR.parents[1]
MODELS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
TOOLS = ",".join(TOOL + t for t in ("get", "search", "update", "add_action"))
CLAUDE = shutil.which("claude") or "claude"
TIMEOUT_S = 600


def mcp_config(base_url: str) -> str:
    return json.dumps({"mcpServers": {"movidesk": {
        "command": "uv", "args": ["run", "--quiet", "--project", str(SERVER_DIR), "movidesk-server"],
        "env": {"MOVIDESK_API_TOKEN": "fake-token", "MOVIDESK_AGENT_EMAIL": "eu@rozac.com.br",
                "MOVIDESK_BASE_URL": base_url},
    }}})


def claude_turn(model: str, prompt: str, cfg_path: str, cwd: str, session: str | None) -> dict:
    cmd = [CLAUDE, "-p", "--model", model,
           "--setting-sources", "project", "--plugin-dir", str(PLUGIN_DIR), "--add-dir", str(PLUGIN_DIR / "skills"),
           "--strict-mcp-config", "--mcp-config", cfg_path, "--allowedTools", TOOLS,
           "--output-format", "stream-json", "--verbose", "--max-turns", "25"]
    if session:
        cmd += ["--resume", session]
    try:
        proc = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, check=False,
                              encoding="utf-8", timeout=TIMEOUT_S)
        lines, err = proc.stdout.splitlines(), proc.stderr[-2000:]
    except subprocess.TimeoutExpired:
        lines, err = [], f"timeout após {TIMEOUT_S}s"

    calls, by_id, final, mcp_status = [], {}, {}, None
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            mcp_status = ev.get("mcp_servers")
        elif ev.get("type") == "assistant":
            for b in ev.get("message", {}).get("content", []):
                if b.get("type") == "tool_use":
                    call = {"name": b["name"], "input": b.get("input") or {}, "result": None, "is_error": None}
                    by_id[b["id"]] = call
                    calls.append(call)
        elif ev.get("type") == "user":
            for b in ev.get("message", {}).get("content", []) if isinstance(ev.get("message", {}).get("content"), list) else []:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in by_id:
                    content = b.get("content")
                    if isinstance(content, list):
                        content = "\n".join(x.get("text", "") for x in content if isinstance(x, dict))
                    by_id[b["tool_use_id"]].update(result=content, is_error=b.get("is_error", False))
        elif ev.get("type") == "result":
            final = ev
    return {"prompt": prompt, "text": final.get("result") or "", "tools": calls, "session": final.get("session_id"),
            "cost_usd": final.get("total_cost_usd") or 0, "num_turns": final.get("num_turns"),
            "tokens": _tokens(final.get("usage") or {}),
            "duration_ms": final.get("duration_ms"), "is_error": final.get("is_error", True),
            "mcp_servers": mcp_status, "stderr_tail": "" if final else err}


def _tokens(usage: dict) -> dict:
    keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    return {k: int(usage.get(k) or 0) for k in keys}


def run_task(model_key: str, task: Task, run_idx: int, out_dir: Path) -> dict:
    fake = FakeMovidesk()
    try:
        with tempfile.TemporaryDirectory(prefix="mvd-agent-", ignore_cleanup_errors=True) as tmp:
            # Caminho longo: o TMP do Windows vem com nome curto (LEONAR~1), e as permissões de
            # leitura do Claude Code não casam com ele, o que negava o Grep do Explore (H7).
            cwd = os.path.realpath(tmp)
            cfg = Path(cwd) / "mcp.json"
            cfg.write_text(mcp_config(fake.base_url), encoding="utf-8")
            for rel, content in task.extra.get("files", {}).items():  # repositório semeado (H7)
                (Path(cwd) / rel).parent.mkdir(parents=True, exist_ok=True)
                (Path(cwd) / rel).write_text(content, encoding="utf-8")
            turns, session = [], None
            for i, prompt in enumerate(task.prompts):
                if i == 1 and task.between_turns:
                    task.between_turns(fake)
                fake.turn = i
                turn = claude_turn(MODELS[model_key], prompt, str(cfg), cwd, session)
                turns.append(turn)
                session = turn["session"]
                if not session:
                    break
        run = Run(turns=turns, requests=fake.requests)
        results = []
        for name, fn in task.checks:
            try:
                ok = bool(fn(run))
            except Exception as exc:  # noqa: BLE001  # verificação quebrada conta como falha, com o motivo
                ok, name = False, f"{name} (erro na verificação: {exc})"
            results.append({"check": name, "pass": ok})
    finally:
        fake.close()

    record = {"task": task.id, "model": MODELS[model_key], "run": run_idx,
              "passed": sum(r["pass"] for r in results), "total": len(results), "checks": results,
              "cost_usd": round(sum(t["cost_usd"] for t in turns), 4),
              "tool_calls": sum(len([c for c in t["tools"] if c["name"].startswith(TOOL)]) for t in turns),
              "tool_errors": sum(1 for t in turns for c in t["tools"] if c["name"].startswith(TOOL) and c["is_error"]),
              "tokens": {k: sum(t.get("tokens", {}).get(k, 0) for t in turns) for k in _tokens({})},
              "duration_s": round(sum((t["duration_ms"] or 0) for t in turns) / 1000, 1),
              "api_requests": len(fake.requests), "turns": turns, "requests": fake.requests}
    suffix = f"-r{run_idx}" if run_idx else ""
    path = out_dir / model_key / f"{task.id}{suffix}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def rescore(model_dir: Path, only: str) -> int:
    """Útil quando uma verificação estava errada: corrige-se a verificação, não se roda o modelo de novo."""
    by_id = {t.id: t for t in SETS["all"]}
    for path in sorted(model_dir.glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        task = by_id.get(rec["task"])
        if task is None or (only and task.id not in only.split(",")):
            continue
        run = Run(turns=rec["turns"], requests=rec["requests"])
        rec["checks"] = [{"check": n, "pass": bool(fn(run))} for n, fn in task.checks]
        rec["passed"] = sum(c["pass"] for c in rec["checks"])
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        fails = [c["check"] for c in rec["checks"] if not c["pass"]]
        print(f"{rec['task']:28} {rec['passed']}/{rec['total']}" + (f"  FALHOU: {'; '.join(fails)}" if fails else ""))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="haiku", choices=MODELS)
    ap.add_argument("--set", default="main", choices=SETS)
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--out", default="results")
    ap.add_argument("--rescore", action="store_true", help="reconfere os resultados salvos, sem chamar o modelo")
    args = ap.parse_args()
    if args.rescore:
        return rescore(HERE / args.out / args.model, args.only)
    tasks = [t for t in SETS[args.set] if not args.only or t.id in args.only.split(",")]
    out_dir = HERE / args.out
    jobs = [(t, r) for t in tasks for r in range(args.runs)]

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        records = list(pool.map(lambda j: run_task(args.model, j[0], j[1], out_dir), jobs))

    total_cost = 0.0
    for rec in records:
        total_cost += rec["cost_usd"]
        fails = [c["check"] for c in rec["checks"] if not c["pass"]]
        tok = rec["tokens"]
        ctx = tok["input_tokens"] + tok["cache_read_input_tokens"] + tok["cache_creation_input_tokens"]
        print(f"{rec['task']:28} r{rec['run']} {rec['passed']}/{rec['total']}  tools={rec['tool_calls']:2} "
              f"err={rec['tool_errors']} api={rec['api_requests']:2} out={tok['output_tokens']:5} ctx={ctx:7} "
              f"{rec['duration_s']:4.0f}s US${rec['cost_usd']:.3f}" + (f"  FALHOU: {'; '.join(fails)}" if fails else ""))
    passed = sum(r["passed"] for r in records)
    total = sum(r["total"] for r in records)
    n = len(records) or 1
    print(f"\n{args.model} ({args.set}): {passed}/{total} verificações · "
          f"{sum(r['passed'] == r['total'] for r in records)}/{len(records)} tarefas perfeitas · por tarefa: "
          f"{sum(r['tool_calls'] for r in records) / n:.1f} tools, {sum(r['tool_errors'] for r in records) / n:.1f} erros, "
          f"{sum(r['tokens']['output_tokens'] for r in records) / n:.0f} tokens de saída, "
          f"{sum(r['duration_s'] for r in records) / n:.0f}s · custo US${total_cost:.2f}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
