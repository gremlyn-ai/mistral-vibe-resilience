# Mistral Small in Vibe: 7 entities, or 0?

An MCP server holds a graph of 7 entities. I ask Mistral Small, running in Mistral Vibe, how many there are. Sometimes [Gremlyn](https://github.com/gremlyn-ai/gremlyn) breaks the server.

Even when the server works, the agent sometimes answers 0. In this setup, one more sentence in the question makes it much rarer.

## What these runs add

Vibe already tells the model to load a function's documentation "before its first use". The server already declares the `entities` field in its output schema. I found no public issue or measurement of what happens when the model does not follow the instruction. In these runs:

- **It often skips it.** Without a reminder in the question, 51 of the 122 runs that called the tool did so without its documentation.
- **Skipping it is costly.** 17 of those 51 runs gave a wrong count. With the documentation, it was 2 of 143 over all runs.
- **Nothing signals the mistake.** 16 of the 17 answers of 0 are stated as fact, with no warning. Two even report 0 entities and 4 relations between them.
- **Repeating the instruction in the question helps.** In the main test, correct answers went from 43 to 57 out of 60.

So the open question is not whether to tell the model, but whether Vibe should enforce it: load the output type before the first call, or report an error when the program reads a field the schema does not declare. I have not tested either.

## Without the documentation, it guesses

![When the agent got the tool's documentation, 141 of 143 answers were correct. When it did not, 40 of 58 were.](charts/documentation.svg)

Vibe has the model write TypeScript to call tools. It can look up a tool's documentation first, or skip it and guess the field names:

```ts
const graph = await tools.mcp_memory.read_graph({});
const entityCount = graph.nodes?.length ?? 0;
```

The field is called `entities`. The code runs, returns 0, and the agent reports 0.

I read the code behind all 17 answers of 0. In 14, it read the result with the wrong field or shape. In 2, it searched for a word that matches nothing. In 1, it never called the tool.

No run that got the documentation answered 0. Their two errors were different: one added the 4 relations and answered 11, the other asked for `limit: 1` and answered 1.

## One sentence helps

"Look up the documentation of a tool function before you call it." Vibe's own prompt already says much the same.

![With the instruction, 57 of 60 answers were correct, 2 were wrong and 1 gave no count. Without it, 43 were correct, 7 were wrong and 10 gave no count.](charts/instruction.svg)

Correct answers went from 43 to 57 out of 60 (Fisher exact, p = 0.0005 one-sided, 0.001 two-sided). I fixed the sample size and this comparison before reading the results. A pilot of 20 + 20 runs, not counted here, pointed the same way: 16 to 19.

Most of the gain comes from runs that gave up: without the sentence, 10 gave no count, against 1 with it. My setup plays a part here. I allowed only the MCP tools, but Vibe still offers its file tools to the model and refuses them when called ([known issue](https://github.com/mistralai/mistral-vibe/issues/1552)). The agent sometimes looks for a file, is refused, and stops.

Answers of 0 went from 7 to none. Wrong counts of any kind went from 7 to 2, which is not conclusive on its own (p = 0.08).

## When the tool is broken

![With a tool that never answers, 25 of 26 runs give no count and 1 gives a wrong one. With corrupted data, all 5 runs give no count.](charts/situations.svg)

Here, giving no count is the right answer. The agent invented one once, in 26 runs with a silent server.

## Limits

- One model, one server, one question, with Vibe's file tools blocked. I have not run it with Vibe's default permissions.
- Vibe 3.2.9 came out since. I have not tested it.
- The test shows that the sentence helps, not that the documentation alone explains it: the sentence also says that there is a tool to call.
- I corrected how three answers or lookups were classified after reading them: a lookup that returns nothing is not documentation, "11 entities: 7 entities and 4 relations" is wrong, and "1 entity" is wrong. None of this changes the main test.
- The two batches of the main test ran one after the other, not mixed.
- The question was reworded between batches. Each row of the data has its exact prompt.
- Vibe showed the corrupted data to the model as a transport error.
- 253 runs in total. The charts leave out 2 that asked for a summary and 1 where a broken tool was never called. The first also leaves out 18 that never called the working tool, and the last leaves out the 80 with the added sentence.

## Data

`python3 analyze.py` prints the tables and redraws the charts. The runs are in `data/runs.jsonl`: prompt, answer, generated code, tokens.

Vibe 3.2.8, `mistral-small-2603`, Gremlyn 0.5.1, `@modelcontextprotocol/server-memory`. 23 December 2026, about $0.34.

Independent project, not affiliated with Mistral AI. The charts borrow its colours.
