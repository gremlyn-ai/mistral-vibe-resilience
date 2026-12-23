FROM node:22-slim AS node

FROM python:3.12-slim
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && npm install -g @modelcontextprotocol/server-memory@2.2.4 \
 && pip install --no-cache-dir mistral-vibe==3.2.9
COPY graph.jsonl /opt/memory/graph.jsonl
COPY config.toml /opt/vibe/config.toml
