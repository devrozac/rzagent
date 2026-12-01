"""Confere as asserções dos cenários contra as respostas salvas.

Uso: python score_assertions.py <cenarios.json> <pasta de resultados>
Asserções por cenário: must_include (todos), must_include_any (lista de grupos;
em cada grupo, basta um), must_not_include (nenhum). Comparação literal.
"""
import json
import sys
from pathlib import Path

scenarios = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
results = Path(sys.argv[2])
fails = 0
for model_dir in sorted(p for p in results.iterdir() if p.is_dir()):
    for sc in scenarios:
        f = model_dir / f"{sc['id']}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        text = r.get("result") or ""
        a = sc.get("assertions", {})
        problems = [f"falta {t!r}" for t in a.get("must_include", []) if t not in text]
        problems += [f"falta um de {g}" for g in a.get("must_include_any", [])
                     if not any(t in text for t in g)]
        problems += [f"contém {t!r}" for t in a.get("must_not_include", []) if t in text]
        skill = "skill" if r.get("skills_invoked") else "sem skill"
        status = "PASS" if not problems else "FAIL"
        fails += bool(problems)
        print(f"{model_dir.name:6} {sc['id']:34} {status} ({skill}) {'; '.join(problems)}")
sys.exit(1 if fails else 0)
