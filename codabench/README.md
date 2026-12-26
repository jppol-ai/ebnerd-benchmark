# Submit to the EB-NeRD Benchmark

[Open the benchmark on Codabench](https://www.codabench.org/competitions/2469/) · [Get the dataset](https://recsys.eb.dk/)

Evaluate your submission on the official hidden EB-NeRD test set. The optimized v2 scorer runs on Codabench’s default queue, so you can submit without installing Docker or running your own worker.

Upload a ZIP containing either `predictions.txt` (default) or `predictions.bin` (compact) at the archive root. Both formats produce the same scores.

## 1. Rank every candidate

Use the full `ebnerd_testset`. Keep the original order of both the impressions and the articles within each impression. Assign rank **1** to the highest-scoring article, **2** to the next, and so on. Break ties so each rank occurs exactly once.

For example, if the three articles in impression 123 receive scores of 0.2, 0.1 and 0.3, the third article ranks first. Write this line to `predictions.txt` without a header.

```text
123 [2,3,1]
```

Use one space after the ID and no spaces inside the list. Write integer ranks only. Raw model scores, article IDs, zero-based ranks and duplicate ranks are invalid.

Both formats take **13,536,710 rows** in test order.

| Part | Rows | What to include |
|---|---:|---|
| Ranking | 13,336,710 | Rank all candidates in each impression. |
| Beyond accuracy | 200,000 | Keep every row with impression ID `0` and rank all 250 candidates for each user. |

Keep repeated IDs in place. Sorting or grouping by ID can change the order or drop rows. The [NRMS notebook](../examples/quick_start/nrms_ebnerd.ipynb) illustrates the format on validation data. See the [NRMS script](../examples/quick_start/nrms_ebnerd.py) for an example that scores the two parts of the test set separately and combines them before export.

## 2. Create and upload the ZIP

### Text (default)

Put `predictions.txt` at the root of a ZIP archive. If you already have the text file, run this command from its directory.

```sh
zip predictions.zip predictions.txt
```

You can also use the [Python helpers](../src/ebrec/utils/_python.py) to generate the ZIP directly. Supply one impression ID and one sequence of model scores per test row, in the same order.

```python
from ebrec.utils._python import rank_predictions_by_score, write_submission_file

ranks = (rank_predictions_by_score(scores) for scores in scores_by_impression)
write_submission_file(impression_ids, ranks)
```

This creates `predictions.zip` and removes the intermediate text file by default. Check that the two inputs have the same number of rows. The helper stops at the shorter input.

### Compact (optional)

For a smaller upload, use the same complete, one-based rank lists with the compact writer. Regenerate any iterators you have already consumed.

```python
from ebrec.utils._python import write_submission_file

write_submission_file(impression_ids, ranked_scores, format="compact")
```

This creates `predictions-compact.zip` with `predictions.bin` at its root. The writer stores every rank for the ranking impressions and the ordered top 10 candidate positions for each beyond-accuracy user. Those positions cover all top-5 and top-10 metrics. You still supply all 250 ranks per user. Keep your original predictions if you need positions below the top 10 later.

To convert an existing text ZIP, run this from the repository root with Python 3.9 or later. The [converter](../src/ebrec/utils/_compact.py) uses only the standard library and also accepts an uncompressed `predictions.txt`.

```sh
python3 src/ebrec/utils/_compact.py predictions.zip predictions-compact.zip
```

Use the converter to create the binary file. Renaming a text file will fail validation. Preserve the order of every row, including those with repeated IDs.

### Upload

Sign in to [Codabench](https://www.codabench.org/competitions/2469/), register for the benchmark and accept the terms. Upload the ZIP in the active benchmark phase. When scoring finishes, open the submission's detailed results.

<details>
<summary><strong>How to read the report and download your results</strong></summary>

### Read the report

- **Ranking performance** shows full test AUC, MRR, NDCG@5 and NDCG@10. Each impression has equal weight. For impressions with multiple clicks, MRR averages the reciprocal ranks of all clicked articles.
- **Historical 50% sample** shows the fixed subset of 6,668,355 impressions used for the 2024 comparison. Submit the full file even if you only need these scores.
- **Beyond accuracy** describes the top 5 and top 10 recommendations. For diversity, novelty and serendipity, ± gives the standard deviation across users in this submission.
- **User breakdown** shows the mean, standard deviation, minimum, P10, median, P90 and maximum across 200,000 users. P10 and P90 mark the 10th and 90th percentiles. The download also includes P25 and P75.
- **Recommendation mix** shows sentiment, categories and topics. Expand the category mapping to see how the original Danish labels are grouped in English.

When reporting results, specify the test split and the cutoff. Compare results on the same split.

### Download the results

Select **Download all results** at the top of a v2 report. If the embedded viewer blocks downloads, open **Output from scoring step** for the submission and extract `ebnerd-results.zip` from it.

The ZIP contains seven CSV tables and `results.json` with the same full-precision data, the category mapping and notes. All results are aggregated.

| File | Contents |
|---|---|
| `ranking.csv` | Full test and historical sample scores, impression counts and standard deviations |
| `daily.csv` | The same metrics by date and split |
| `beyond_accuracy.csv` | Top 5, top 10, summary statistics and top-5 baselines |
| `categories.csv` | Original Danish categories and English groups |
| `sentiment.csv` and `topics.csv` | Shares for the submission, baselines and user groups |
| `user_groups.csv` | User counts, mean scores and coverage by group and cutoff |

Shares and coverage are fractions. In `categories.csv`, filter `view` to either `original` or `english_group` before summing. To reproduce your overall top 10, select `method=submission`, `group_by=overall` and `top_k=10`. Blank cells indicate unavailable values.

</details>

## If your submission is delayed or fails

**Still queued?** Codabench’s default queue is shared. Submissions may take longer during busy periods or temporary outages. If the delay persists, contact the organizers through the [benchmark page](https://www.codabench.org/competitions/2469/) and include your submission ID and the time you submitted.

**Scoring failed?** Check the first error in the scoring logs. Verify that your ZIP contains one predictions file at the root and that the row count, impression order and ranks match the test set. If you need help, share the submission ID and error message with the organizers.

<details>
<summary><strong>Hosting a remote worker with the organizers</strong></summary>

EB-NeRD currently uses Codabench’s default queue. If delays persist and you’d like to host a worker, contact the organizers first. They’ll need to route submissions to the queue your worker listens to.

The organizers provide `codabench/.env` with the queue’s `BROKER_URL`. Once they confirm that routing is active and your copy is up to date, use the file as provided.

### Before you start

Install [Docker](https://docs.docker.com/get-started/get-docker/) on a dedicated host. The worker needs access to the Docker socket and can process other submissions assigned to the same queue.

From the repository root, enter the worker directory and choose one of the options below.

```sh
cd codabench
```

### Option 1 · Use `workers.sh` (recommended)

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

When the organizers provide an updated `.env`, run `./workers.sh update` from `codabench/` to apply it.

### Option 2 · Run Docker manually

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

When the organizers provide an updated `.env`, wait for active jobs to finish. Stop the worker, run `docker rm ebnerd-worker` and repeat the startup commands to load the new settings.

See Codabench’s [worker setup guide](https://docs.codabench.org/latest/Organizers/Running_a_benchmark/Compute-Worker-Management---Setup/) and [queue routing overview](https://docs.codabench.org/latest/Developers_and_Administrators/Platform-Architecture/) for more details.

</details>
