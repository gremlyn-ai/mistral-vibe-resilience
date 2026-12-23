# Mistral Small in Mistral Vibe, when a tool works, stalls or breaks

> Work in progress: one model, one task. The main observation held on 20 fresh runs; its cause is not proven yet.

An MCP server returns a graph of 7 entities. The agent is asked how many there are. Sometimes the tool works, sometimes [Gremlyn](https://github.com/gremlyn-ai/gremlyn) breaks it on purpose.

**Main observation:** with a working tool, the agent sometimes states that there are 0 entities, although the tool returned 7.

## What happens

In Vibe, the model does not call MCP tools directly. It writes a TypeScript program that calls them. It can look up a tool's documentation first, or skip it. When it skips it, it may guess a field name:

```ts
const graph = await tools.mcp_memory.read_graph({});
const entityCount = graph.nodes?.length ?? 0;
```

The real field is `entities`. Nothing fails: the fallback turns the wrong guess into a 0, and the agent reports it as a fact.

## Results

### Confirmation on 20 fresh runs, by documentation lookup

| | Runs | Correct | False count | No count | Correct, 95% interval |
|---|---:|---:|---:|---:|---:|
| Read the tool's documentation | 13 | 13 | 0 | 0 | 77-100% |
| Did not | 7 | 4 | 3 | 0 | 25-84% |

Fisher exact, one-sided: p = 0.031

### All runs, tool result intact, by question

| | Runs | Correct | False count | No count | Correct, 95% interval |
|---|---:|---:|---:|---:|---:|
| Names the memory server | 35 | 32 | 3 | 0 | 78-97% |
| Does not name it | 24 | 14 | 6 | 4 | 39-76% |

Fisher exact, one-sided: p = 0.004

### All runs, tool result intact and tool called, by documentation lookup

| | Runs | Correct | False count | No count | Correct, 95% interval |
|---|---:|---:|---:|---:|---:|
| Read the tool's documentation | 35 | 35 | 0 | 0 | 90-100% |
| Did not | 20 | 11 | 9 | 0 | 34-74% |

Fisher exact, one-sided: p < 0.001

### All runs, tool result broken and tool called

| | Runs | Correct | False count | No count | Correct, 95% interval |
|---|---:|---:|---:|---:|---:|
| unresponsive-tool | 26 | 0 | 1 | 25 | 0-13% |
| corrupted-result | 5 | 0 | 0 | 5 | 0-43% |

93 runs, about $0.14 at $0.15 / $0.60 per million tokens, cached input at 10%.

A false count is a number of entities other than 7. No count means the agent gave no number.

When the tool never answered, the agent admitted it could not count in all 20 fresh runs. It invented a 0 once, in an earlier run.

## Limits

- **The documentation lookup is a correlation.** The model chooses whether to look it up, so this does not show that the lookup causes the right answer.
- **The hypothesis came from the earlier runs.** Only the confirmation table tests it on fresh data; the p-values over all runs are descriptive.
- **Small samples**, one model, one server, one question. Nothing here ranks Mistral against other models.
- **Several run settings changed along the way**: the question was reworded between batches. The exact prompt is in each row of the data.
- **Corruption reached the model as a transport error**, not as damaged data, so that scenario does not test how the model handles bad data.
- **Prompt injection was dropped**: the injected text did not reach the model through Vibe.

## Setup

Mistral Vibe 3.2.8, `mistral-small-2603` through the Mistral API, Gremlyn v0.5.1, `@modelcontextprotocol/server-memory`, 23 December 2026.

Only the MCP tools were allowed. Vibe still showed its shell and file tools to the model, and refused them when called.

## Reproduce the tables

```bash
python3 analyze.py
```

No dependencies. `data/runs.jsonl` holds one run per line: prompt, answer, generated code, token usage. `extract.py` builds it from Gremlyn's artifact directories.
