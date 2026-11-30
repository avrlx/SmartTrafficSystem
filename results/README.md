# Results policy and verification record

`results/` holds locally generated CSV experiments. Generated CSV files are
ignored by Git so temporary tuning output cannot be mistaken for an official
benchmark.

## Historical results

The checked-in `preliminary_normal_seed_2000.csv` and local `tuning.csv` were
generated before simulation revision `v2.1-stop-line-clearance`. They are kept
as historical evidence and must not be compared with current runs. Current
evaluation writes `results/tuning_v2_1.csv`, whose controller version records
the simulation revision to prevent accidental duplicate suppression across
physics changes.

## Verified checks

- The complete automated suite passed: 75 tests, executed 30 November 2026.
- A clean local copy passed the same suite, imported every package, ran a
  five-second headless simulation, and measured saturated fixed-timer capacity
  at 27.8 vehicles/minute (556 departures in 1,200 seconds).
- Short headless runs exercised Fixed Timer, Tuned Timer, Smart Rule, Smart
  Rule plus Ambulance Override, and Q-learning on the same normal-scenario,
  seed-2000 schedule.

## Preliminary measured comparison (historical)

The following is a real, non-locked development measurement saved in
`results/preliminary_normal_seed_2000.csv`: normal scenario, seed 2000,
1,200 simulated seconds. The Q-table was trained locally for 50 episodes on
training seeds 1000–1049 (41 serialized states). It is a single-seed smoke
comparison, not an official ranking.

| Controller | Passed | Average wait (s) | Ambulance delay (s) |
|---|---:|---:|---:|
| Fixed Timer | 243 | 26.33 | 2.38 |
| Tuned Timer | 243 | 26.33 | 2.38 |
| Smart Rule | 242 | 26.35 | 0.88 |
| Smart Rule + Ambulance Override | 242 | 26.27 | 0.00 |
| Q-learning | 240 | 32.37 | 3.00 |

## Public tuning evaluation (historical)

The public tuning suite has been run and saved in `results/tuning.csv`: all
seven scenarios, all 20 tuning seeds, 1,200 simulated seconds, and all five
controllers (700 unique records). Q-learning used the locally trained
50-episode table, whose digest is stored in each of its CSV records. These are
tuning—not locked-test—results.

| Controller | Records | Mean wait (s) | Mean throughput/hour | Mean ambulance delay (s) |
|---|---:|---:|---:|---:|
| Fixed Timer | 140 | 41.45 | 1127.87 | 14.55 |
| Tuned Timer | 140 | 41.45 | 1127.87 | 14.55 |
| Smart Rule | 140 | 33.67 | 1134.32 | 8.32 |
| Smart Rule + Ambulance Override | 140 | 33.97 | 1134.41 | 8.30 |
| Q-learning | 140 | 42.05 | 1124.91 | 11.68 |

These aggregates are useful for tuning and demonstration discussion, but they
are not official locked-test claims. No locked 50-seed results exist.

## Current public tuning evaluation

The corrected `v2.1-stop-line-clearance` simulation was evaluated across all
seven scenarios, all 20 public tuning seeds, and all five controllers. The
new 700-row output is saved in `results/tuning_v2_1.csv`. These are current
development measurements, not locked-test claims.

| Controller | Records | Mean wait (s) | Mean throughput/hour | Mean ambulance delay (s) |
|---|---:|---:|---:|---:|
| Fixed Timer | 140 | 39.00 | 1130.29 | 14.46 |
| Tuned Timer | 140 | 39.00 | 1130.29 | 14.46 |
| Smart Rule | 140 | 31.06 | 1137.49 | 7.76 |
| Smart Rule + Ambulance Override | 140 | 31.63 | 1137.45 | 7.89 |
| Q-learning | 140 | 40.07 | 1127.66 | 11.31 |

## How to produce reviewable tuning data

```bash
python3 -m training.evaluate --scenario all --controller all
```

This uses all seven scenarios and the 20 public tuning seeds. Saved records
contain controller configuration, scenario, seed, duration, all shared
metrics, and UTC timestamp. Do not use `LOCKED_TEST_SEEDS` for training or
tuning.

## Simulation assumptions

The model represents one four-way, one-lane junction with straight-through
vehicles. It models queues, entry backlog, signal clearance, maximum waits,
and ambulance preemption; it is not calibrated for deployment on a real road.
