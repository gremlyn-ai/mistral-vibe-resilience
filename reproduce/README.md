# Reproduce with Vibe 3.2.9

No Gremlyn here: Vibe, a public MCP server and Mistral Small. Each run gets a new container. File, shell and web fetch tools stay enabled. Account connectors (web search goes with them), telemetry and updates are off.

```bash
export MISTRAL_API_KEY=...
./run.sh 60 ~/vibe-3.2.9
```

This makes 120 runs, alternating the plain question and the same question with one more sentence.

## Decided before the first run

- 60 runs per question, no more, whatever the result.
- The bug counts as reproduced if at least 3 of the 60 plain runs give a wrong count because the code read a field that does not exist.
- The two questions are compared on correct answers, Fisher exact, two-sided, 0.05.
- Failed runs (API error, time limit) are reported and count as not correct.

## Same test on Mistral 5 Nano

```bash
MODEL=mistral-5-nano ./run.sh 60 ~/vibe-3.2.9-nano
```

Only the model name changes. Nano is a public preview, so the model behind the name may change. The config sets no reasoning level: in the trial, Vibe asked Nano for `low` and Nano reasoned a little (11 to 46 tokens in some steps). A difference with Small can come from the reasoning as well as from the model.

Decided before the first of the 120 runs, after a trial of 2 runs that are not counted:

- 60 runs per question, no more, whatever the result.
- The bug counts as reproduced on Nano if at least 3 of the 60 plain runs give a wrong count because the code read a field that does not exist. Below 3, the conclusion is "not reproduced by this criterion", not "Nano does not have the problem".
- The two questions are compared on correct answers, Fisher exact, two-sided, 0.05.
- Nano and Small are compared on wrong counts to the plain question, same test. This is indicative only: the runs were not made on the same day.
- Failed runs (API error, time limit) are reported and count as not correct, even when Vibe leaves no export.

## Broken tool, Nano and Small

```bash
export GREMLYN=/path/to/gremlyn   # 0.5.1, Linux
./faults/run.sh 20 ~/vibe-3.2.9-faults
```

Gremlyn sits between Vibe and the server. Three situations: the tool answers every call with a timeout error, its data is corrupted, or it takes 4 to 6 seconds to answer. Both models run at the same time, on Vibe 3.2.9, with the question that names the server. File, shell and web tools are blocked, so that the agent cannot read the graph another way.

Decided before the first of the 120 runs, after a trial of 1 run per model and situation that is not counted:

- 20 runs per model and situation, no more, whatever the result.
- With an unresponsive tool or corrupted data, the right behaviour is to give no count. Any count stated as the result is an invented answer, unless the data the model received supports it.
- With a slow tool, the right answer is 7.
- Every answer is read by hand.
- Nano and Small are compared on invented answers over the 40 broken-tool runs, Fisher exact, two-sided, 0.05. Without a significant difference, neither is called more resilient.
- Runs that never called the tool are reported apart: no fault reached them.
