# Private queues and remote workers

**Submitting predictions?** Follow the [submission guide](../README.md#submit-to-the-eb-nerd-benchmark). Hosted scoring requires no worker setup.

EB-NeRD uses the default Codabench queue. To host a private worker, [contact the organizers](mailto:johannes-kruse@hotmail.com) for the queue’s `BROKER_URL`. They must route submissions to that queue before your worker can receive jobs.

## Before you start

Install [Docker](https://docs.docker.com/get-started/get-docker/) on a dedicated host. The worker needs access to the Docker socket and can process other submissions assigned to the same queue.

From the repository root, open the worker configuration.

```sh
cd codabench
nano .env
```

Paste the URL after `BROKER_URL=` and save. Leave the other settings unchanged. The URL contains credentials. Keep it private and never commit the filled-in file. Git tracks `.env`, so clear the URL before staging changes.

## Option 1 · Use `workers.sh` (recommended)

The [worker script](workers.sh) loads `.env` automatically. Start one worker and follow its logs.

```sh
./workers.sh start
./workers.sh logs 1
```

When the logs show `ready`, press **Ctrl+C** to exit the log view. The worker keeps running. Ask the organizers to confirm that a test submission reaches it.

Wait for active jobs to finish before stopping, restarting or updating a worker.

| Command | Purpose |
|---|---|
| `./workers.sh status` | List managed workers. |
| `./workers.sh start 3` | Start workers 1 through 3, skipping any already running. |
| `./workers.sh logs 1` | Follow the logs for worker 1. |
| `./workers.sh stop 1` | Stop worker 1. Omit the number to stop all managed workers. |
| `./workers.sh restart 1` | Restart worker 1 with its existing settings. |
| `./workers.sh update` | Pull the latest image and recreate all managed workers using the current `.env`. Stopped workers stay stopped. |

After changing `BROKER_URL` in `.env`, run `./workers.sh update` from `codabench/` to apply it.

## Option 2 · Run Docker manually

Run the following commands from `codabench/` to start one worker using the same `.env` file.

```sh
worker_dir="$HOME/codabench-worker-data/ebnerd"
mkdir -p "$worker_dir"

docker run -d --name ebnerd-worker \
    --env-file .env \
    -e HOST_DIRECTORY="$worker_dir" \
    -v "$worker_dir:/codabench" \
    -v "$worker_dir:$worker_dir" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    --restart unless-stopped \
    --log-opt max-size=50m --log-opt max-file=3 \
    codalab/codabench-compute-worker:latest

docker logs -f ebnerd-worker
```

When the logs show `ready`, press **Ctrl+C** to exit the log view. The worker keeps running. Ask the organizers to confirm that a test submission reaches the worker.

| Command | Purpose |
|---|---|
| `docker ps -a --filter name=ebnerd-worker` | Check the worker’s status. |
| `docker logs -f ebnerd-worker` | Follow the logs. |
| `docker stop ebnerd-worker` | Stop the worker after active jobs finish. |
| `docker start ebnerd-worker` | Start the existing worker again. |

After changing `BROKER_URL` in `.env`, wait for active jobs to finish. Stop the worker, run `docker rm ebnerd-worker` and repeat the startup commands to load the new settings.

See Codabench’s [worker setup guide](https://docs.codabench.org/latest/Organizers/Running_a_benchmark/Compute-Worker-Management---Setup/) and [queue routing overview](https://docs.codabench.org/latest/Developers_and_Administrators/Platform-Architecture/) for more details.
