import argparse
import json
import os
import subprocess
import sys
import tempfile


def toml(value):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{toml(k)} = {toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(toml(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def vibe_server(name, server):
    if "url" in server:
        entry = {"name": name, "transport": "streamable-http", "url": server["url"]}
    else:
        entry = {"name": name, "transport": "stdio",
                 "command": [server["command"], *server.get("args", [])],
                 "env": server.get("env", {}), "cwd": os.getcwd()}
    return {**entry, "startup_timeout_sec": 60, "tool_timeout_sec": 120}


def vibe_config(servers, model):
    config = {
        "active_model": model,
        "enable_telemetry": False,
        "enable_update_checks": False,
        "enable_auto_update": False,
        "enable_connectors": False,
        "enable_subagents": False,
        "include_project_context": False,
        "models": {model: {"name": model, "alias": model, "provider": "mistral"}},
        "mcp_servers": [vibe_server(n, s) for n, s in servers.items()],
    }
    return "".join(f"{key} = {toml(value)}\n" for key, value in config.items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--mcp-config", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--max-turns", type=int, default=20)
    ap.add_argument("--max-tokens", type=int, default=300000)
    args = ap.parse_args()

    if not os.environ.get("MISTRAL_API_KEY"):
        sys.exit("MISTRAL_API_KEY is not set")

    with open(args.mcp_config, encoding="utf-8") as f:
        servers = json.load(f)["mcpServers"]

    with tempfile.TemporaryDirectory(prefix="gremlyn-vibe-") as tmp:
        home, work = os.path.join(tmp, "home"), os.path.join(tmp, "work")
        os.mkdir(home)
        os.mkdir(work)
        with open(os.path.join(home, "config.toml"), "w", encoding="utf-8") as f:
            f.write(vibe_config(servers, args.model))

        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("VIBE_")}
        env["VIBE_HOME"] = home
        command = ["vibe", f"--prompt={args.prompt}", "--output", "text", "--auto-approve", "--trust",
                   "--max-turns", str(args.max_turns), "--max-tokens", str(args.max_tokens),
                   "--output-dir", os.path.join(os.path.dirname(os.path.abspath(args.mcp_config)), "vibe")]
        for name in servers:
            command += ["--enabled-tools", f"{name}_*"]
        return subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())
