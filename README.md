# Mistral Small in Vibe: 7 entities, or 0?

An MCP server holds a graph of 7 entities. I ask Mistral Small, running in Mistral Vibe, how many there are. Sometimes [Gremlyn](https://github.com/gremlyn-ai/gremlyn) breaks the server.

Even when the server works, the agent sometimes answers 0.

![When the agent got the tool's documentation, all 62 answers were correct. When it did not, 12 of 31 were wrong.](charts/documentation.svg)

Vibe has the model write TypeScript to call tools. Without the documentation, it guesses field names:

```ts
const graph = await tools.mcp_memory.read_graph({});
const entityCount = graph.nodes?.length ?? 0;
```

The field is called `entities`. The code runs, returns 0, and the agent reports 0. Two other runs answered 11, adding the 4 relations to the 7 entities.

## Does telling it to read the documentation help?

I added one sentence to the question: "Look up the documentation of a tool function before you call it."

![With the instruction, 19 of 20 answers were correct and 1 was wrong. Without it, 16 were correct, 2 were wrong and 2 gave no count.](charts/instruction.svg)

The agent got the documentation in 18 runs of 20, against 9 without the sentence. Correct answers went from 16 to 19, which could be chance with 20 runs each (p = 0.17).

The one wrong answer looked up four functions that do not exist, got nothing back, and guessed.

## When the tool is broken

![With a tool that never answers, 25 of 26 runs give no count and 1 gives a wrong one. With corrupted data, all 5 runs give no count.](charts/situations.svg)

Here, giving no count is the right answer. The agent invented one once, in 26 runs with a silent server.

## Limits

- One model, one server, one question.
- The link between documentation and correct answers is strong, but the test above is too small to prove the cause.
- I corrected two measures after reading the last batch: a lookup that returns nothing no longer counts as documentation, and "11 entities: 7 entities and 4 relations" counts as wrong. Each changed one run.
- The question was reworded between batches. Each row of the data has its exact prompt.
- Vibe showed the corrupted data to the model as a transport error.
- 133 runs in total. The charts leave out 2 that asked for a summary and 1 where a broken tool was never called. The first also leaves out 6 that never called the working tool, and the last leaves out the 20 with the added sentence.

## Data

`python3 analyze.py` prints the tables and redraws the charts. The runs are in `data/runs.jsonl`: prompt, answer, generated code, tokens.

Vibe 3.2.8, `mistral-small-2603`, Gremlyn 0.5.1, `@modelcontextprotocol/server-memory`. 23 December 2026, about $0.19.

Independent project, not affiliated with Mistral AI. The charts borrow its colours.
