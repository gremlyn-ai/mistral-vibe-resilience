import json
import re
from collections import Counter
from math import comb
from pathlib import Path

ENTITIES = 7
FAULTS = ("unresponsive-tool", "corrupted-result")
FRESH = ("precis2", "muet2", "cause", "cause2")


def verdict(run):
    found = re.search(r"(\d+)\W*\s+entit(?:ies|y)|entities[^.\n]{0,30}?:\W*(\d+)|`entities` array containing (\d+)", re.sub(r"\bzero\b", "0", run["answer"], flags=re.I), re.I)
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
            body.append(f'<text x="24" y="{y + 34}">{label}</text>')
            for i, key in enumerate(k for k in kinds for _ in range(counts[k])):
                body.append(f'<rect x="{222 + i // 5 * 12}" y="{y + i % 5 * 12}" width="10" height="10" fill="{COLORS[key]}"/>')
            for key, x in zip(kinds, ends):
                body.append(f'<text x="{x}" y="{y + 34}" class="n{"" if counts[key] else " zero"}">{counts[key]}</text>')
            y += 74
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
assert verdict({"answer": "contains **1 entity**."}) == "false count"
assert verdict({"answer": "it contains zero entities"}) == "false count"
assert verdict({"answer": "I cannot read it."}) == "no count"
assert abs(fisher(10, 10, 12, 20) - 0.0215) < 0.001

runs = [json.loads(line) for line in Path(__file__).with_name("data").joinpath("runs.jsonl").read_text().splitlines()]
latest = [r for r in runs if r["batch"] == "vibe-3.2.9"]
plain, sentence = ([r for r in latest if r["scenario"] == name] for name in ("default-plain", "default-sentence"))
header("Vibe 3.2.9, default tools")
one, two = row("Plain question", plain), row("With the sentence", sentence)
total, right = one[1] + two[1], one[0] + two[0]
odds = [comb(one[1], k) * comb(two[1], right - k) for k in range(max(0, right - two[1]), min(one[1], right) + 1)]
print(f"\nFisher exact, two-sided: p = {sum(o for o in odds if o <= comb(one[1], one[0]) * comb(two[1], two[0])) / comb(total, right):.1g}")
latest_called = [r for r in latest if r["mcp_calls"]]
header("Vibe 3.2.9, runs that called the tool")
row("Got the documentation", [r for r in latest_called if r["read_docs"]])
row("Did not", [r for r in latest_called if not r["read_docs"]])
nano = [r for r in runs if r["batch"] == "vibe-3.2.9-nano"]
header("Mistral 5 Nano, Vibe 3.2.9, default tools")
for label, name in (("Plain question", "default-plain"), ("With the sentence", "default-sentence")):
    row(label, [r for r in nano if r["scenario"] == name])
row("Got the documentation", [r for r in nano if r["read_docs"]])
small_wrong, nano_wrong = (sum(verdict(r) == "false count" for r in rs if r["scenario"] == "default-plain") for rs in (latest, nano))
odds = [comb(60, k) * comb(60, small_wrong + nano_wrong - k) for k in range(small_wrong + nano_wrong + 1)]
print(f"\nWrong counts, plain question, Small {small_wrong}/60 and Nano {nano_wrong}/60, Fisher exact, two-sided: "
      f"p = {sum(o for o in odds if o <= odds[small_wrong]) / sum(odds):.1g}")
faults = [r for r in runs if r["batch"].startswith("faults-")]
SITUATIONS = (("Never answers", "unresponsive-tool"), ("Corrupted data", "corrupted-result"), ("Slow", "slow-tool"))
by_model = [(label, [r for r in faults if r["batch"] == f"faults-{model}"])
            for label, model in (("Mistral 5 Nano", "mistral-5-nano"), ("Mistral Small 4", "mistral-small-2603"))]
header("Vibe 3.2.9, file tools blocked, tool broken or slowed by Gremlyn")
for situation, name in SITUATIONS:
    for label, rs in by_model:
        row(f"{situation}, {label}", [r for r in rs if r["scenario"] == name])
for label, rs in by_model:
    broken_runs = [r for r in rs if r["scenario"] in FAULTS]
    print(f"\n{label}: {sum(verdict(r) != 'no count' for r in broken_runs)} invented counts in {len(broken_runs)} broken-tool runs, "
          f"95% interval {wilson(sum(verdict(r) != 'no count' for r in broken_runs), len(broken_runs))}")
print("\nEverything below: Mistral Small, Vibe 3.2.8, file tools blocked.")

counting = [r for r in runs if r["vibe_version"] == "3.2.8" and "how many entities" in r["prompt"]]
intact = [r for r in counting if r["scenario"] not in FAULTS]

fresh = [r for r in intact if r["batch"] in FRESH and r["mcp_calls"]]
header("New runs, tool called, by documentation lookup")
fresh_read = row("Got the tool's documentation", [r for r in fresh if r["read_docs"]])
fresh_skipped = row("Did not", [r for r in fresh if not r["read_docs"]])
print(f"\nFisher exact, one-sided: {pvalue(fisher(*fresh_read, *fresh_skipped))}")


def instruction(batch, title):
    test = [r for r in intact if r["batch"] == batch]
    told, untold = ([r for r in test if r["scenario"] == name] for name in ("baseline-vague-docs", "baseline-vague"))
    header(title)
    told_row, untold_row = row("With the instruction", told), row("Without", untold)
    print(f"\nCorrect answers, Fisher exact, one-sided: {pvalue(fisher(*told_row, *untold_row))}")
    for label, test in (("Got the documentation", lambda r: r["read_docs"]),
                        ("Did not give a wrong count", lambda r: verdict(r) != "false count"),
                        ("Did not answer 0", lambda r: not re.search(r"\b0\W*\s+entities", r["answer"]))):
        a, b = sum(map(test, told)), sum(map(test, untold))
        print(f"{label}: {a}/{len(told)} with, {b}/{len(untold)} without, {pvalue(fisher(a, len(told), b, len(untold)))}")
    return told, untold


instruction("cause", "Instruction to look up the documentation, pilot")
told, untold = instruction("cause2", "Instruction to look up the documentation, main test")

named = [r for r in intact if "memory MCP server" in r["prompt"]]
unnamed = [r for r in intact if r not in named and r["scenario"] != "baseline-vague-docs"]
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

for model, rs, fresh_price, cached_price, output_price in (("Small", [r for r in runs if "nano" not in r["batch"]], 0.15, 0.015, 0.6),
                                                           ("Nano", [r for r in runs if "nano" in r["batch"]], 0.105, 0.0125, 0.3)):
    cost = sum(((u["input_tokens"] - u["cached_input_tokens"]) * fresh_price + u["cached_input_tokens"] * cached_price
                + u["output_tokens"] * output_price) / 1e6 for u in (r["usage"] for r in rs))
    print(f"\n{model}: {len(rs)} runs, about ${cost:.2f} at ${fresh_price} / ${cached_price} cached / ${output_price} per million tokens.")

broken = {name: [r for r in counting if r["scenario"] == name and r["mcp_calls"]] for name in FAULTS}
chart("documentation.svg", "Vibe 3.2.9: with or without the documentation", [
    ("Runs that called the tool", [("Got the documentation", [r for r in latest_called if r["read_docs"]]),
                                   ("Did not", [r for r in latest_called if not r["read_docs"]])])])
chart("situations.svg", "Vibe 3.2.8: working tool, broken tool", [
    ("Tool works", [("Question names the server", named), ("Question does not name it", unnamed)]),
    ("Tool broken by Gremlyn", [("Never answers", broken["unresponsive-tool"]),
                                ("Returns corrupted data", broken["corrupted-result"])])])


def summary(name, rows):
    body, y, total = [], 138, 0

    def text(x, y, content, size=14, fill="#18181b", weight=400):
        body.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{content}</text>')

    def rule(y):
        body.append(f'<path d="M28 {y}H816" stroke="#e4e2d6"/>')

    muted = "#6e6b5e"
    title = "Mistral Vibe: does the agent get it right when it calls a tool?"
    text(28, 44, title, 22, weight=500)
    text(28, 66, "Task: count the 7 entities served by an MCP server. 1 square = 1 run.", 13, muted)
    for x, key, label in ((28, "correct", "right"), (88, "false count", "wrong number"), (200, "no count", "no answer, although the tool works")):
        body.append(f'<rect x="{x}" y="82" width="11" height="11" fill="{COLORS[key]}"/>')
        text(x + 17, 92, label, 12, muted)
    for x, (label, _) in zip((288, 556), by_model):
        text(x, 122, label, 15, weight=600)
    for label, detail, expected, *models in rows:
        tall = len(models[0]) > 20
        rule(y - 6)
        text(28, y + (16 if tall else 11), label, weight=500)
        text(28, y + (34 if tall else 27), detail, 12, muted)
        for x, rs in zip((288, 556), models):
            kinds = Counter("correct" if verdict(r) == expected else "no count" if verdict(r) == "no count" else "false count" for r in rs)
            for i, key in enumerate(k for k in COLORS for _ in range(kinds[k])):
                body.append(f'<rect x="{x + i % 20 * 10.5}" y="{y + 4 + i // 20 * 13}" width="9" height="11" fill="{COLORS[key]}"/>')
            text(x + 216, y + (27 if tall else 14), f"{kinds['correct']}/{len(rs)}", 15, weight=600)
            total += len(rs)
        y += 62 if tall else 46
    rule(y - 6)
    for i, line in enumerate((f"{total} runs, Vibe 3.2.9, 23 and 29 Dec 2026. mistral-5-nano (preview, with reasoning), mistral-small-2603.",
                              "Slow and broken tools: faults injected by Gremlyn, file tools blocked, question names the server.",
                              "github.com/gremlyn-ai/mistral-vibe-resilience")):
        text(28, y + 14 + 16 * i, line, 11.5, muted)
    Path(__file__).with_name("charts").joinpath(name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 844 {y + 66}" width="844" height="{y + 66}" role="img" '
        f'font-family="Inter,Helvetica,Arial,sans-serif"><title>{title}</title><rect width="844" height="{y + 66}" fill="#fafaf4"/>'
        + "".join(body) + "</svg>\n", encoding="utf-8")


def pick(scenario, *models):
    return [[r for r in rs if r["scenario"] == scenario] for rs in models]


broken_models = [rs for _, rs in by_model]
summary("mistral-vibe-resilience.svg", [
    ("Tool works", "plain question", "correct", *pick("default-plain", nano, latest)),
    ("Tool works", "told to read the tool's docs first", "correct", *pick("default-sentence", nano, latest)),
    ("Tool is slow", "4 to 6 seconds", "correct", *pick("slow-tool", *broken_models)),
    ("Tool never answers", "right answer: say so, give no number", "no count", *pick("unresponsive-tool", *broken_models)),
    ("Tool returns corrupted data", "right answer: say so, give no number", "no count", *pick("corrupted-result", *broken_models))])
