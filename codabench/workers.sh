#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} != "$0" ]]; then
    echo "Run ./workers.sh directly instead of sourcing it." >&2
    return 2
fi
set -euo pipefail

cd "$(dirname "$0")"
image=codalab/codabench-compute-worker:latest
label=org.ebnerd.codabench.worker=true
action=${1:-help}
number=${2-1}

usage() {
    echo "Usage: $0 {start [count]|stop [number]|restart [number]|update [number]|status|logs [number]|help}"
}

case "$action" in
    start|logs|stop|restart|update)
        [[ $# -le 2 && $number =~ ^[1-9][0-9]*$ ]] || { usage >&2; exit 2; } ;;
    status) [[ $# == 1 ]] || { usage >&2; exit 2; } ;;
    help|-h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac

if [[ $action == start || $action == update || $action == restart ]]; then
    if [[ ! -r .env ]] || ! grep -Eq '^BROKER_URL=[^[:space:]]+$' .env; then
        echo "Ask the organizers for BROKER_URL and set it in codabench/.env before running a worker." >&2
        exit 1
    fi
fi

create_worker() {
    local name=$1 dir="$HOME/codabench-worker-data/$1"
    mkdir -p "$dir"
    docker create --name "$name" --label "$label" \
        -v "$dir:/codabench" -v "$dir:$dir" \
        -v /var/run/docker.sock:/var/run/docker.sock \
        --env-file .env -e HOST_DIRECTORY="$dir" \
        --restart unless-stopped --log-opt max-size=50m --log-opt max-file=3 \
        "$image" >/dev/null
}

if [[ $action == status ]]; then
    exec docker ps -a --filter "label=$label" --format 'table {{.Names}}\t{{.Status}}'
fi

workers=$(docker ps -a --filter "label=$label" --format '{{.Names}}')
if [[ $action == logs || ( $action != start && $# == 2 ) ]]; then
    name="compute_worker_$number"
    grep -Fxq "$name" <<< "$workers" || { echo "No managed worker $number" >&2; exit 1; }
    if [[ $action == logs ]]; then exec docker logs -f "$name"; fi
    workers=$name
fi

if [[ $action == start ]]; then
    for ((i=1; i<=number; i++)); do
        name="compute_worker_$i"
        if ! grep -Fxq "$name" <<< "$workers"; then
            # Docker rejects name conflicts with containers outside this script.
            create_worker "$name"
        fi
        if [[ $(docker inspect -f '{{.State.Running}}' "$name") == true ]]; then
            echo "$name already running"
        else
            docker start "$name"
        fi
    done
    exit 0
fi

if [[ -z $workers ]]; then
    echo "No managed workers."
    exit 0
fi
if [[ $action == update ]]; then
    docker pull "$image"
fi

for name in $workers; do
    running=$(docker inspect -f '{{.State.Running}}' "$name")
    case "$action" in
        stop|restart)
            if [[ $running == true || ( $action == restart && $# == 2 ) ]]; then
                docker "$action" "$name"
            fi
            ;;
        update)
            if [[ $running == true ]]; then docker stop "$name"; fi
            docker rm "$name"
            create_worker "$name"
            if [[ $running == true ]]; then docker start "$name"; fi
            ;;
    esac
done
