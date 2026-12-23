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
