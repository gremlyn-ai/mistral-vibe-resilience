import json
import re
from collections import Counter
from math import comb
from pathlib import Path

ENTITIES = 7
FAULTS = ("unresponsive-tool", "corrupted-result")
FRESH = ("precis2", "muet2", "cause")


def verdict(run):
    found = re.search(r"(\d+)\W*\s+entities|entities[^.\n]{0,30}?:\W*(\d+)|`entities` array containing (\d+)", run["answer"], re.I)
    if not found:
        return "no count"
    return "correct" if int(next(filter(None, found.groups()))) == ENTITIES else "false count"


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


COLORS = {"correct": "#ffaf00", "false count": "#e51300", "no count": "#bfbcac"}
LEGEND = {"correct": "correct", "false count": "wrong", "no count": "no count"}
STYLE = """text{font:14px Inter,'Helvetica Neue',Helvetica,Arial,sans-serif;fill:#18181b}
.title{font-size:21px;font-weight:500;letter-spacing:-.4px}.muted{font-size:12px;fill:#6e6b5e}
.n{font-size:15px;text-anchor:end}.zero{fill:#8b8879}line{stroke:#e4e2d6}"""


def chart(name, title, groups):
    kinds = [k for k in COLORS if any(verdict(r) == k for _, rows in groups for _, rs in rows for r in rs)]
    ends = [736 - 62 * (len(kinds) - 1 - i) for i in range(len(kinds))]
    body, y = [], 66
    for key, x in zip(kinds, ends):
        body.append(f'<text x="{x}" y="{y + 14}" class="muted" text-anchor="end">{LEGEND[key]}</text>'
                    f'<rect x="{x - 12}" y="{y - 14}" width="12" height="12" fill="{COLORS[key]}"/>')
    body.append(f'<text x="222" y="{y + 14}" class="muted">1 square = 1 run</text>')
    y += 26
    for group, rows in groups:
        body.append(f'<line x1="0" x2="760" y1="{y}" y2="{y}"/><text x="24" y="{y + 23}" class="muted">{group}</text>')
        y += 32
        for label, rs in rows:
            counts = Counter(map(verdict, rs))
            body.append(f'<text x="24" y="{y + 25}">{label}</text>')
            for i, key in enumerate(k for k in kinds for _ in range(counts[k])):
                body.append(f'<rect x="{222 + i // 3 * 14}" y="{y + i % 3 * 14}" width="12" height="12" fill="{COLORS[key]}"/>')
            for key, x in zip(kinds, ends):
                body.append(f'<text x="{x}" y="{y + 25}" class="n{"" if counts[key] else " zero"}">{counts[key]}</text>')
            y += 56
        y += 2
    out = Path(__file__).with_name("charts")
    out.mkdir(exist_ok=True)
    out.joinpath(name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {y}" width="760" height="{y}" role="img">'
        f'<title>{title}</title><style>{STYLE}</style><rect width="760" height="{y}" fill="#fafaf4"/>'
        f'<text x="24" y="38" class="title">{title}</text>' + "".join(body) + "</svg>\n", encoding="utf-8")


assert verdict({"answer": "contains **0 entities**."}) == "false count"
assert verdict({"answer": "**Entities in the knowledge graph:** 7"}) == "correct"
assert verdict({"answer": "contains **11 entities**: 7 entities and 4 relations"}) == "false count"
assert verdict({"answer": "I cannot read it."}) == "no count"
assert abs(fisher(10, 10, 12, 20) - 0.0215) < 0.001

runs = [json.loads(line) for line in Path(__file__).with_name("data").joinpath("runs.jsonl").read_text().splitlines()]
counting = [r for r in runs if "how many entities" in r["prompt"]]
intact = [r for r in counting if r["scenario"] not in FAULTS]

fresh = [r for r in intact if r["batch"] in FRESH and r["mcp_calls"]]
header("New runs, tool called, by documentation lookup")
fresh_read = row("Got the tool's documentation", [r for r in fresh if r["read_docs"]])
fresh_skipped = row("Did not", [r for r in fresh if not r["read_docs"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*fresh_read, *fresh_skipped))}")

test = [r for r in intact if r["batch"] == "cause"]
told = [r for r in test if r["scenario"] == "baseline-vague-docs"]
untold = [r for r in test if r["scenario"] == "baseline-vague"]
header("Same question, with or without the instruction to look up the documentation")
told_row, untold_row = row("With the instruction", told), row("Without", untold)
print(f"\nFisher exact, one-sided: {pvalue(fisher(*told_row, *untold_row))}")
lookups = [(sum(r["read_docs"] for r in rs), len(rs)) for rs in (told, untold)]
print(f"Got the documentation: {lookups[0][0]}/{lookups[0][1]} with, {lookups[1][0]}/{lookups[1][1]} without, "
      f"{pvalue(fisher(*lookups[0], *lookups[1]))}")

named = [r for r in intact if "memory MCP server" in r["prompt"]]
unnamed = [r for r in intact if r not in named and r not in told]
header("All runs, tool result intact, by question")
precise = row("Names the memory server", named)
vague = row("Does not name it", unnamed)
print(f"\nFisher exact, one-sided: {pvalue(fisher(*precise, *vague))}")

called = [r for r in intact if r["mcp_calls"]]
header("All runs, tool result intact and tool called, by documentation lookup")
read = row("Got the tool's documentation", [r for r in called if r["read_docs"]])
skipped = row("Did not", [r for r in called if not r["read_docs"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*read, *skipped))}")

header("All runs, tool result broken and tool called")
for name in FAULTS:
    row(name, [r for r in counting if r["scenario"] == name and r["mcp_calls"]])

cost = sum(((u["input_tokens"] - u["cached_input_tokens"]) * 0.15 + u["cached_input_tokens"] * 0.015
            + u["output_tokens"] * 0.6) / 1e6 for u in (r["usage"] for r in runs))
print(f"\n{len(runs)} runs, about ${cost:.2f} at $0.15 / $0.60 per million tokens, cached input at 10%.")

broken = {name: [r for r in counting if r["scenario"] == name and r["mcp_calls"]] for name in FAULTS}
earlier = [r for r in called if r not in fresh]
chart("documentation.svg", "Working tool: with or without its documentation", [
    (name, [("Got the documentation", [r for r in rs if r["read_docs"]]),
            ("Did not", [r for r in rs if not r["read_docs"]])])
    for name, rs in (("First runs", earlier), ("New runs, to check the pattern", fresh))])
chart("instruction.svg", "Asking the agent to read the documentation", [
    ("Same question", [("With the instruction", told), ("Without", untold)])])
chart("situations.svg", "Working tool, broken tool", [
    ("Tool works", [("Question names the server", named), ("Question does not name it", unnamed)]),
    ("Tool broken by Gremlyn", [("Never answers", broken["unresponsive-tool"]),
                                ("Returns corrupted data", broken["corrupted-result"])])])
