# Mistral Small in Vibe: 7 entities, or 0?

An MCP server holds a graph of 7 entities. I ask Mistral Small, running in Mistral Vibe 3.2.9 with its default tools, how many there are.

The server works. In 11 runs of 60, the agent still answers 0.

![Plain question: 32 of 60 correct, 11 wrong, 17 with no count. With one more sentence: 56 correct, 3 wrong, 1 with no count.](charts/instruction.svg)

## What goes wrong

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

So the open question is not whether to tell the model, but whether Vibe should enforce it: load the output type before the first call, or report an error when the program reads a field the schema does not declare. I have not tested either.

I wrote the plan and pushed it before the first run: [reproduce/](reproduce/).

## When the tool is broken

These runs came first, on Vibe 3.2.8 with its file tools blocked. [Gremlyn](https://github.com/gremlyn-ai/gremlyn) sat between Vibe and the server and broke it on purpose. That is how I noticed the wrong counts on a working one.

![With a tool that never answers, 25 of 26 runs give no count and 1 gives a wrong one. With corrupted data, all 5 runs give no count.](charts/situations.svg)

With a broken tool, giving no count is the right answer. The agent invented one once, in 26 runs with a silent server.

## Limits

- One model, one server, one question.
- The question does not name the server, which makes it harder. On 3.2.8, naming it gave 32 correct answers of 35, and the 3 wrong ones also read a field that does not exist.
- The model chose whether to read the documentation, so the link with correct answers is not proof of cause.
- Documentation does not prevent every error. One run asked for `limit: 1` and answered 1.
- The added sentence helps, but it also hints that there is a tool to call. The test does not separate the two effects.
- I corrected how four kinds of answers or lookups were classified after reading them, for example "zero" written as a word. None changes a conclusion.
- On 3.2.8, the question was reworded between batches, and Vibe showed the corrupted data to the model as a transport error.

## Data

`python3 analyze.py` prints every table, including the 253 runs on 3.2.8, and redraws the charts. The 373 runs are in `data/runs.jsonl`: prompt, answer, generated code, tokens.

`mistral-small-2603`, `@modelcontextprotocol/server-memory`, Gremlyn 0.5.1. 23 December 2026, about $0.48.

Independent project, not affiliated with Mistral AI. The charts borrow its colours.
