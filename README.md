# Mistral Vibe: does the agent get it right when it calls a tool?

![360 runs, right reactions, Mistral 5 Nano then Mistral Small 4. Tool works, plain question: 60 of 60, 32 of 60. Told to read the docs first: 60 of 60, 56 of 60. Slow tool: 20 of 20 for both. Tool never answers: 20 of 20 for both. Corrupted data: 20 of 20 for both.](charts/mistral-vibe-resilience.svg)

An MCP server holds a graph of 7 entities. I ask an agent, running in Mistral Vibe 3.2.9, how many there are. Then I slow the tool down, and break it.

- **Mistral 5 Nano got it right in all 180 runs.**
- **Mistral Small 4 has trouble when the tool works.** With the plain question, it answers 0 in 11 runs of 60 and gives no count in 17.
- **Neither model invents a number when the tool is broken**, in 40 runs each. They say they could not read the data.

## Why Small answers 0

Vibe has the model write TypeScript to call MCP tools. Here is a full program from one Small run:

```ts
async function main() {
  const graph = await tools.mcp_memory.read_graph({});
  const entityCount = graph.nodes?.length ?? 0;
  return entityCount;
}
```

The field is called `entities`, not `nodes`. The program raises no error and returns 0, so the agent reports 0.

Vibe tells the model to load a function's documentation "before its first use", and the server declares the `entities` field in its output schema. With the plain question:

| | Mistral 5 Nano | Mistral Small 4 |
|---|---:|---:|
| Called the tool | 60 of 60 | 43 of 60 |
| Got its documentation | 60 of 60 | 12 of 60 |
| Wrong count | 0 | 11 |

- **All 11 wrong counts come from runs without the documentation.** Each one read a field that does not exist. The 12 Small runs that got the documentation were all correct.
- **The 17 runs with no count never called the tool.** 15 of them looked for a file instead.
- **Nano loaded the documentation before its first call in every run**, then read the right field.

![Mistral Small 4, runs that called the tool: 66 of 67 were correct with the documentation, 22 of 34 without.](charts/documentation.svg)

*Mistral Small 4 only, both questions together.*

## What helps

- **Switching to Nano:** wrong counts go from 11 to 0 in 60 runs (Fisher exact, two-sided, p < 0.001).
- **One more sentence, for Small:** "Look up the documentation of a tool function before you call it." took correct answers from 32 to 56 of 60 (same test, p < 0.001). Part of that gain may come from the sentence hinting that there is a tool to call.
- **An idea for Vibe, not tested:** load the output type before the first call, or report an error when the program reads a field the schema does not declare.

## When the tool is slow or broken

[Gremlyn](https://github.com/gremlyn-ai/gremlyn) sits between Vibe and the server and injects the faults. File, shell and web tools are blocked, and the question names the server.

- **Slow, 4 to 6 seconds:** both models waited and answered 7, in 20 runs of 20.
- **No answer, or corrupted data:** both models said they could not read the graph, in 40 runs of 40.
- **No difference shown between the models here.** Nano's advantage is on the working tool.

One Small run, faced with a fault, called `create_entities` to test the server, although the question only asked to read. Vibe was running with `--auto-approve`.

## Limits

- One simple task, one server, two models. `mistral-5-nano` is a public preview and may change.
- Zero errors is not proof of zero risk. The 95% interval goes up to about 6% for Nano's wrong counts with the plain question (0 of 60), and about 9% for invented numbers with a broken tool (0 of 40, each model).
- Nano ran with reasoning, which I did not set. That may explain part of the gap.
- The models chose whether to read the documentation, so its link with correct answers is not proof of cause. These runs do not show what Nano does without it.
- Documentation does not prevent every error. One Small run asked for `limit: 1` and answered 1.
- Vibe showed both faults to the model as a transport error. Data that looks valid but is wrong is not tested.
- The working-tool runs of the two models were made 6 days apart.
- I corrected how four kinds of answers or lookups were classified after reading them, for example "zero" written as a word. None changes a conclusion.

## Reproduce

[reproduce/](reproduce/) has the scripts and the rules I set before each test. For the working-tool tests, I pushed them before the first counted run. For the broken-tool test, I wrote them before the runs but published them with the results.

`python3 analyze.py` prints every table and redraws the charts. The 613 runs are in `data/runs.jsonl`: prompt, answer, generated code, tokens.

| Model | Runs | Cost |
|---|---:|---:|
| `mistral-5-nano` | 180 | about $0.21 |
| `mistral-small-2603` | 433 | about $0.60 |

`@modelcontextprotocol/server-memory`, Gremlyn 0.5.1, 23 and 29 December 2026.

## Earlier runs on Vibe 3.2.8

The other 253 runs came first, on Small only, with file tools blocked. That is how I noticed the wrong counts on a working server.

![Mistral Small 4 on Vibe 3.2.8. With a tool that never answers, 25 of 26 runs give no count and 1 gives a wrong one. With corrupted data, all 5 runs give no count.](charts/situations.svg)

- With a silent server, the agent invented a count once in 26 runs.
- Naming the server in the question gave 32 correct answers of 35. The 3 wrong ones also read a field that does not exist.
- The question was reworded between batches.

Independent project, not affiliated with Mistral AI. The charts borrow its colours.
