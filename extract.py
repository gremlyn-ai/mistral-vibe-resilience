import json
import sys
from pathlib import Path


def strings(node, key=None):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, key)
    elif isinstance(node, str):
        yield key, node


def documents(path):
    text = path.read_text(encoding="utf-8")
    for chunk in text.splitlines() if path.suffix == ".jsonl" else [text]:
        try:
            yield json.loads(chunk)
        except ValueError:
            continue


def run(path):
    file = path / "vibe/export.json"
    export = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"outcome": "no export"}
    prompt, read_docs, code, calls = None, False, [], 0
    for file in sorted((path / "vibe/session").rglob("*.json*")):
        for doc in documents(file):
            payload = doc.get("payload") if isinstance(doc, dict) else None
            if isinstance(payload, dict):
                if payload.get("method") == "turn/start":
                    prompt = payload["params"]["message"][0]["text"]
                request = payload.get("request") or {}
                if doc.get("type") == "action_intent" and (request.get("call") or {}).get("group_name") == "mcp_memory":
                    calls += 1
            for key, text in strings(doc):
                read_docs |= text.startswith("---\nmode: details") and "\nloadedFunctionCount: 0\n" not in text
                if key == "code" and "mcp_memory" in text and text not in code:
                    code.append(text)
    answer = path / "answer.txt"
    log = path / "events.jsonl"
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    name = path.name.rsplit("-", 1)[0].rstrip("-")
    return {
        "batch": path.parent.name, "scenario": name, "run": path.name.rsplit("-", 1)[1], "prompt": prompt,
        "vibe_version": export.get("vibe_version"), "started_at": export.get("started_at"), "outcome": export["outcome"],
        "steps": export.get("steps"), "usage": export.get("usage"), "read_docs": read_docs, "mcp_calls": calls, "code": code,
        "reactions": [e["details"].get("reaction") for e in events],
        "answer": answer.read_text(encoding="utf-8").strip() if answer.exists() else "",
    }


for root in sys.argv[1:]:
    for path in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        print(json.dumps(run(path), ensure_ascii=False))
