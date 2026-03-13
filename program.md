# autoresearch — compression edition

This is an experiment to have the LLM autonomously discover optimal zstd
compression parameters by empirical search.

## Setup

To set up a new experiment, work with the user to:

1. **Agree on a run tag**: propose a tag based on today's date (e.g. `mar5`). The branch `autoresearch/<tag>` must not already exist — this is a fresh run.
2. **Create the branch**: `git checkout -b autoresearch/<tag>` from current master.
3. **Read the in-scope files**: The repo is small. Read these files for full context:
   - `evaluate.py` — fixed corpus download, evaluation function, and TIME_BUDGET. Do not modify.
   - `compress.py` — the file you modify. Contains zstd parameters and the compress function.
4. **Verify corpus exists**: Check that `~/.cache/compression_bench/silesia/` exists with the 12 Silesia files. If not, tell the human to run `uv run evaluate.py`.
5. **Initialize results.tsv**: Create `results.tsv` with just the header row. The baseline will be recorded after the first run.
6. **Confirm and go**: Confirm setup looks good.

Once you get confirmation, kick off the experimentation.

## Experimentation

Each experiment compresses the full Silesia corpus (~207 MB) using zstd with your chosen parameters. The goal is to minimize `compression_ratio` (total_compressed / total_original). Lower is better.

You launch each run simply as: `uv run compress.py`

**What you CAN do:**
- Modify `compress.py` — this is the only file you edit. Tune any zstd parameter: `COMPRESSION_LEVEL`, `WINDOW_LOG`, `CHAIN_LOG`, `HASH_LOG`, `SEARCH_LOG`, `MIN_MATCH`, `TARGET_LENGTH`, `STRATEGY`.

**What you CANNOT do:**
- Modify `evaluate.py`. It is read-only. It contains the fixed evaluation function and corpus loading.
- Install new packages or add dependencies. Use only what's in `pyproject.toml`.
- Modify the `evaluate_compression_ratio` function. It is the ground truth.

**The goal is simple: get the lowest compression_ratio.** Since compression is much faster than model training, many experiments can be run within the 5-minute TIME_BUDGET. However, be mindful that high-quality strategies (BTULTRA, BTULTRA2) with large WINDOW_LOG can get very slow — if a run takes longer than TIME_BUDGET seconds total, treat it as a failure.

**Speed is a soft constraint.** Some slowdown is acceptable for meaningful compression gains. But if a run exceeds 5 minutes, it would fail in production (log as crash/discard).

**Simplicity criterion**: All else being equal, simpler is better. A parameter set that achieves the same ratio as a more complex one should be preferred. A single-parameter change that yields improvement is ideal.

**The first run**: Your very first run should always establish the baseline — run `compress.py` as-is.

## Output format

Once the script finishes it prints a summary like this:

```
---
compression_ratio:   0.312500
compression_seconds: 18.4
compression_level:   3
window_log:          23
chain_log:           16
hash_log:            19
search_log:          3
min_match:           3
target_length:       0
strategy:            2
```

You can extract the key metric from the log file:

```
grep "^compression_ratio:" run.log
```

## Logging results

When an experiment is done, log it to `results.tsv` (tab-separated, NOT comma-separated — commas break in descriptions).

The TSV has a header row and 5 columns:

```
commit	compression_ratio	compression_seconds	status	description
```

1. git commit hash (short, 7 chars)
2. compression_ratio achieved (e.g. 0.312500) — use 0.000000 for crashes
3. compression_seconds (e.g. 18.4) — use 0.0 for crashes
4. status: `keep`, `discard`, or `crash`
5. short text description of what this experiment tried

Example:

```
commit	compression_ratio	compression_seconds	status	description
a1b2c3d	0.312500	18.4	keep	baseline
b2c3d4e	0.308200	24.1	keep	level 5 with window_log 24
c3d4e5f	0.314000	18.3	discard	lower hash_log to 17
d4e5f6g	0.000000	0.0	crash	BTULTRA2 with window_log 27 (OOM)
```

## The experiment loop

The experiment runs on a dedicated branch (e.g. `autoresearch/mar5`).

LOOP FOREVER:

1. Look at the git state: the current branch/commit we're on
2. Tune `compress.py` with an experimental idea by directly hacking the parameters.
3. `git commit`
4. Run the experiment: `uv run compress.py > run.log 2>&1` (redirect everything — do NOT use tee or let output flood your context)
5. Read out the results: `grep "^compression_ratio:\|^compression_seconds:" run.log`
6. If the grep output is empty, the run crashed. Run `tail -n 50 run.log` to read the error and attempt a fix. If you can't get things to work after a few attempts, give up.
7. Record the results in the tsv (NOTE: do not commit results.tsv, leave it untracked by git)
8. If compression_ratio improved (lower), "advance" the branch by keeping the commit
9. If compression_ratio is equal or worse, `git reset` back to where you started

**Timeout**: If a run exceeds 5 minutes wall-clock, kill it and treat it as a failure (discard and revert). Run: `timeout 300 uv run compress.py > run.log 2>&1` to enforce this.

**Crashes**: If a run crashes (OOM, invalid parameter, bug), use your judgment: if it's something dumb and easy to fix (e.g. a typo, an out-of-range parameter value), fix it and re-run. If the idea is fundamentally broken, log as `crash` and move on.

**Parameter ranges** (for reference):
- `COMPRESSION_LEVEL`: 1–22
- `WINDOW_LOG`: 10–27 (larger = better compression, more memory)
- `CHAIN_LOG`: 6–28
- `HASH_LOG`: 6–26
- `SEARCH_LOG`: 1–9
- `MIN_MATCH`: 3–7
- `TARGET_LENGTH`: 0+ (0 = auto)
- `STRATEGY`: FAST, DFAST, GREEDY, LAZY, LAZY2, BTLAZY2, BTOPT, BTULTRA, BTULTRA2

**NEVER STOP**: Once the experiment loop has begun (after the initial setup), do NOT pause to ask the human if you should continue. The human might be asleep, or away, and expects you to continue working *indefinitely* until manually stopped. You are autonomous. If you run out of ideas, think harder — try combined parameter changes, check zstd documentation for interactions between parameters, re-examine near-misses for patterns. The loop runs until the human interrupts you, period.
