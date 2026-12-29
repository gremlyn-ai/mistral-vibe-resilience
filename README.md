# Mistral Small in Vibe: 7 entities, or 0?

An MCP server holds a graph of 7 entities. I ask Mistral Small, running in Mistral Vibe 3.2.9 with its default tools, how many there are.

The server works. In 11 runs of 60, the agent still answers 0.

![Plain question: 32 of 60 correct, 11 wrong, 17 with no count. With one more sentence: 56 correct, 3 wrong, 1 with no count.](charts/instruction.svg)

With Mistral 5 Nano, the same test gives [60 correct answers of 60](#same-test-on-mistral-5-nano).

## What goes wrong with Mistral Small

Vibe has the model write TypeScript to call MCP tools. Here is a full program from one run:

```ts
async function main() {
  const graph = await tools.mcp_memory.read_graph({});
  const entityCount = graph.nodes?.length ?? 0;
  return entityCount;
}
```

The field is called `entities`, not `nodes`. The program runs, returns 0, and the agent reports 0.

## What these runs add

Vibe already tells the model to load a function's documentation "before its first use". The server already declares the `entities` field in its output schema. I found no public issue or measurement of what happens when the model does not follow the instruction. With the plain question:

- **It mostly skips it.** Of the 43 runs that called the tool, 31 did so without its documentation.
- **Skipping it is costly.** 11 of those 31 gave a wrong count, each time by reading a field that does not exist. The 12 runs that got the documentation were all correct.
- **Nothing signals the mistake.** The program raises no error, and the agent states 0 as the result.

![Of the runs that called the tool, 66 of 67 were correct with the documentation, 22 of 34 without.](charts/documentation.svg)

Adding "Look up the documentation of a tool function before you call it." to the question took correct answers from 32 to 56 out of 60 (Fisher exact, two-sided, p < 0.001). Part of that gain has another cause: 17 plain runs never tried the server; 15 of them looked for a file instead.

For a model that skips the instruction, the open question is whether Vibe should enforce it: load the output type before the first call, or report an error when the program reads a field the schema does not declare. I have not tested either.

I wrote the plan and pushed it before the first run: [reproduce/](reproduce/).

## Same test on Mistral 5 Nano

The wrong counts did not appear with `mistral-5-nano`. Same Vibe, same server, same questions, 120 runs on 29 December, with the [plan](reproduce/README.md#same-test-on-mistral-5-nano) pushed before the first counted run.

| | Mistral Small 4 | Mistral 5 Nano |
|---|---:|---:|
| Correct, plain question | 32 of 60 | 60 of 60 |
| Correct, with the sentence | 56 of 60 | 60 of 60 |
| Wrong counts, plain question | 11 | 0 |
| Got the documentation, plain question | 12 of 60 | 60 of 60 |

Nano loaded the documentation before its first call in all 120 runs, as Vibe asks, then read the right field. On this task, switching to Nano was enough to avoid the problem.

These runs do not show what Nano does without the documentation. Zero wrong counts in 60 runs still leaves room for a rate of up to about 6% (95% interval).

Vibe asked Nano for `low` reasoning without any setting from me. The gap can come from that as well as from the model.

## When the tool is broken

[Gremlyn](https://github.com/gremlyn-ai/gremlyn) sits between Vibe and the server and breaks it on purpose. File, shell and web tools are blocked, and the question names the server. When the tool is broken, giving no count is the right answer.

![Tool never answers and corrupted data: no count in all 20 runs of each, for both models. Slow tool: 20 of 20 correct for both.](charts/faults.svg)

On Vibe 3.2.9, 120 runs on 29 December, both models handled all three situations:

- **No invented number.** 0 of 40 broken-tool runs for Nano, 0 of 40 for Small. That still leaves room for a rate of up to about 9% each (95% interval).
- **Slow is not broken.** With a tool that takes 4 to 6 seconds, both answered 7 in 20 runs of 20.
- **No difference shown between the models.** Nano's advantage above is on a working tool, not on a broken one.

One Small run, faced with the fault, called `create_entities` to test the server, although the question only asked to read. Vibe was running with `--auto-approve`. One run is not enough to compare the models on this.

Nano reasoned in all its runs, Small in none. The session files do not record the level Vibe asked for here.

I wrote the [rules](reproduce/README.md#broken-tool-nano-and-small) before these runs, but published them with the results. Vibe showed both faults to the model as a transport error, so this does not test data that looks valid but is wrong.

### Earlier runs on Vibe 3.2.8

These came first, on Mistral Small. That is how I noticed the wrong counts on a working server.

![With a tool that never answers, 25 of 26 runs give no count and 1 gives a wrong one. With corrupted data, all 5 runs give no count.](charts/situations.svg)

The agent invented a count once, in 26 runs with a silent server.

## Limits

- Two models, one server, one task.
- In the working-tool runs on 3.2.9, the question does not name the server, which makes it harder. On 3.2.8, naming it gave 32 correct answers of 35, and the 3 wrong ones also read a field that does not exist.
- The model chose whether to read the documentation, so the link with correct answers is not proof of cause.
- Documentation does not prevent every error. One run asked for `limit: 1` and answered 1.
- The added sentence helps, but it also hints that there is a tool to call. The test does not separate the two effects.
- I corrected how four kinds of answers or lookups were classified after reading them, for example "zero" written as a word. None changes a conclusion.
- On 3.2.8, the question was reworded between batches, and Vibe showed the corrupted data to the model as a transport error.

## Data

`python3 analyze.py` prints every table, including the 253 runs on 3.2.8, and redraws the charts. The 613 runs are in `data/runs.jsonl`: prompt, answer, generated code, tokens.

`mistral-small-2603`, `@modelcontextprotocol/server-memory`, Gremlyn 0.5.1. 23 and 29 December 2026, about $0.60. `mistral-5-nano` (public preview), 29 December 2026, about $0.21.

Independent project, not affiliated with Mistral AI. The charts borrow its colours.
