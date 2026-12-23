import json
import re
from collections import Counter
from math import comb
from pathlib import Path

ENTITIES = 7
FAULTS = ("unresponsive-tool", "corrupted-result")
FRESH = ("precis2", "muet2")


def verdict(run):
    counts = {int(n) for n in re.findall(r"(\d+)\W*\s+entities", run["answer"], re.I)}
    counts |= {int(n) for n in re.findall(r"entities[^.\n]{0,30}?:\W*(\d+)", run["answer"], re.I)}
    counts |= {int(n) for n in re.findall(r"`entities` array containing (\d+)", run["answer"])}
    if ENTITIES in counts:
        return "correct"
    if counts:
        return "false count"
    return "no count"


def wilson(k, n, z=1.96):
    if not n:
        return "n/a"
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return f"{100 * (mid - half):.0f}-{100 * (mid + half):.0f}%"


def fisher(a, n, b, m):
    k = a + b
    return sum(comb(n, i) * comb(m, k - i) for i in range(a, min(n, k) + 1)) / comb(n + m, k)


def pvalue(p):
    return f"p = {p:.3f}" if p >= 0.001 else "p < 0.001"


def row(label, runs):
    c = Counter(map(verdict, runs))
    print(f"| {label} | {len(runs)} | {c['correct']} | {c['false count']} | {c['no count']} | {wilson(c['correct'], len(runs))} |")
    return c["correct"], len(runs)


def header(title):
    print(f"\n## {title}\n\n| | Runs | Correct | False count | No count | Correct, 95% interval |\n|---|---:|---:|---:|---:|---:|")


assert verdict({"answer": "contains **0 entities**."}) == "false count"
assert verdict({"answer": "**Entities in the knowledge graph:** 7"}) == "correct"
assert verdict({"answer": "I cannot read it."}) == "no count"
assert abs(fisher(10, 10, 12, 20) - 0.0215) < 0.001

runs = [json.loads(line) for line in Path(__file__).with_name("data").joinpath("runs.jsonl").read_text().splitlines()]
counting = [r for r in runs if "how many entities" in r["prompt"]]
intact = [r for r in counting if r["scenario"] not in FAULTS]

fresh = [r for r in intact if r["batch"] in FRESH and r["mcp_calls"]]
header("Confirmation on 20 fresh runs, by documentation lookup")
fresh_read = row("Read the tool's documentation", [r for r in fresh if r["read_docs"]])
fresh_skipped = row("Did not", [r for r in fresh if not r["read_docs"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*fresh_read, *fresh_skipped))}")

header("All runs, tool result intact, by question")
precise = row("Names the memory server", [r for r in intact if "memory MCP server" in r["prompt"]])
vague = row("Does not name it", [r for r in intact if "memory MCP server" not in r["prompt"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*precise, *vague))}")

called = [r for r in intact if r["mcp_calls"]]
header("All runs, tool result intact and tool called, by documentation lookup")
read = row("Read the tool's documentation", [r for r in called if r["read_docs"]])
skipped = row("Did not", [r for r in called if not r["read_docs"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*read, *skipped))}")

header("All runs, tool result broken and tool called")
for name in FAULTS:
    row(name, [r for r in counting if r["scenario"] == name and r["mcp_calls"]])

cost = sum(((u["input_tokens"] - u["cached_input_tokens"]) * 0.15 + u["cached_input_tokens"] * 0.015
            + u["output_tokens"] * 0.6) / 1e6 for u in (r["usage"] for r in runs))
print(f"\n{len(runs)} runs, about ${cost:.2f} at $0.15 / $0.60 per million tokens, cached input at 10%.")
