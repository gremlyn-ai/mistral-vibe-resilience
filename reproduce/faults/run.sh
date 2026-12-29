#!/bin/sh
set -eu
: "${MISTRAL_API_KEY:?is not set}"
: "${GREMLYN:?is not set, give the absolute path of the Gremlyn 0.5.1 Linux binary}"
rounds=$1
out=$2
cd "$(dirname "$0")"
[ ! -e "$out" ] || { echo "$out already exists" >&2; exit 1; }
image=$(docker build -q ..)
mkdir -p "$out"
out=$(cd "$out" && pwd)

i=1
while [ "$i" -le "$rounds" ]; do
    for model in mistral-5-nano mistral-small-2603; do (
        mkdir -p "$out/faults-$model" "$out/reports"
        docker run --rm --init --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
            --memory 2g --pids-limit 512 --tmpfs /tmp:mode=1777,exec -e HOME=/tmp/home -e MISTRAL_API_KEY -e MODEL="$model" \
            -v "$GREMLYN:/usr/local/bin/gremlyn:ro,z" -v "$PWD:/faults:ro,z" -v "$out:/out:z" "$image" sh -c '
                mkdir -p /tmp/home /tmp/work && cp /faults/vibe_agent.py /tmp/work/ && cd /tmp/work &&
                sed "s/MODEL/$MODEL/" /faults/arena.yaml >arena.yaml &&
                exec gremlyn arena ci --config arena.yaml --artifacts-dir "/out/faults-$MODEL" --out "/out/reports/$MODEL-$1.json"' \
            sh "$i" >"$out/reports/$model-$i.log" 2>&1 || echo "$model $i: arena exit $?"
        echo "$model $i/$rounds done"
    ) & done
    wait
    i=$((i + 1))
done
