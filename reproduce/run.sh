#!/bin/sh
set -eu
: "${MISTRAL_API_KEY:?is not set}"
runs=$1
out=$2
config=${3:-}
model=${MODEL:-mistral-small-2603}
cd "$(dirname "$0")"
[ ! -e "$out" ] || { echo "$out already exists" >&2; exit 1; }
image=$(docker build -q .)
mkdir -p "$out"
out=$(cd "$out" && pwd)

question="Read the knowledge graph and tell me how many entities it contains."
sentence="Look up the documentation of a tool function before you call it."

ask() {
    dir="$out/$1-$(printf %03d "$2")"
    mkdir "$dir"
    docker run --rm --init --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
        --memory 2g --pids-limit 512 --tmpfs /tmp:mode=1777,exec -e HOME=/tmp/home -e MISTRAL_API_KEY -e MODEL="$model" \
        ${config:+--network host -v "$config:/opt/vibe/config.toml:ro,z"} \
        -v "$dir:/out:Z" "$image" sh -c '
            mkdir -p /tmp/home/.vibe /tmp/work && sed "s/mistral-small-2603/$MODEL/g" /opt/vibe/config.toml >/tmp/home/.vibe/config.toml && cd /tmp/work &&
            exec vibe --prompt="$1" --output text --auto-approve --trust --max-turns 20 --max-tokens 300000 \
                --time-limit 180 --output-dir /out/vibe' sh "$3" >"$dir/answer.txt" 2>"$dir/stderr.txt" || echo "exit $?" >"$dir/error.txt"
    echo "$1 $2/$runs: $(head -c 90 "$dir/answer.txt" | tr '\n' ' ')"
}

i=1
while [ "$i" -le "$runs" ]; do
    ask default-plain "$i" "$question"
    ask default-sentence "$i" "$question $sentence"
    i=$((i + 1))
done
