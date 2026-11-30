# Smart Traffic Light System — presentation notes

## Project overview

Traffic congestion causes avoidable delay, especially for emergency vehicles.
This offline project simulates one four-way junction and compares fixed and
adaptive signal controllers under exactly the same seeded traffic schedules.
The Q-learning controller learns tabular action values from queue state; it
does not call an AI service or use a machine-learning framework.

## What the demonstration shows

Start `python3 -m visualization.dashboard --scenario normal --seed 42`.
The left side is Fixed Timer and the right is Learning Light. Both receive one
precomputed arrival/ambulance schedule. The screen shows phase, queues, wait,
throughput, ambulance status, and the available Q-values. Ambulance priority
still passes through yellow/all-red clearance. Use Results only after saving a
real tuning evaluation. The current preliminary normal-scenario smoke check
uses one public tuning seed, so it is not a claim that Q-learning outperforms
the baselines.

## Results summary

The historical public tuning evaluation ran all seven scenarios across 20 public seeds:
700 saved records. Mean wait / ambulance delay in seconds were Fixed Timer
41.45 / 14.55, Tuned Timer 41.45 / 14.55, Smart Rule 33.67 / 8.32, Smart Rule
+ Ambulance Override 33.97 / 8.30, and the current 50-episode Q-table 42.05 /
11.68. These are historical tuning aggregates from `results/tuning.csv`,
generated before simulation revision `v2.1-stop-line-clearance`, not locked
test results. The learned policy should therefore be presented as an
inspectable prototype, not as the strongest controller in the current model.

After the `v2.1-stop-line-clearance` correction, the full public matrix was
rerun: seven scenarios × 20 public seeds × five controllers = 700 records.
Mean wait / ambulance delay in seconds were Fixed Timer 39.00 / 14.46, Tuned
Timer 39.00 / 14.46, Smart Rule 31.06 / 7.76, Smart Rule + Ambulance Override
31.63 / 7.89, and Q-learning 40.07 / 11.31. These are current public tuning
results, not locked-test results.

## 60-second pitch

“Our project is an offline simulation of a four-way traffic junction. We
compare fixed timing with a custom tabular Q-learning controller under the
same seeded traffic and ambulance events, so the comparison is fair. The
controller sees current queue and signal state, selects the next axis, and the
safety signal layer always enforces yellow and all-red clearance. Ambulances
are prioritized without bypassing those safety phases. We measure every
arriving vehicle, including backlog and unfinished journeys, and save
reproducible CSV results. This is a learning and evaluation prototype—not a
real-road controller.”

## Judge questions

1. **Is the idea new?** No. Adaptive signals and priority routing are known;
   our contribution is a transparent implementation, fair evaluation, and
   explainable demonstration.
2. **Why Q-learning from scratch?** The small discrete state/action space is
   appropriate for a tabular method and keeps the project offline and
   inspectable.
3. **Why not always select the longer queue?** That rule ignores switching
   cost, clearance time, and future traffic; it remains a useful baseline.
4. **How do you prevent memorization?** Training, tuning, and locked seeds are
   disjoint; the locked set has not yet been used.
5. **How does ambulance priority work?** An ambulance requests its axis, but
   the state machine retains the mandatory safe clearance.
6. **What if the AI chooses badly?** The signal safety layer constrains it,
   while fixed and rule-based controllers remain comparable fallbacks.
7. **Would this work on a real road?** Not without extensive sensing,
   calibration, regulatory approval, and real-world validation.
8. **How are results fair?** Every controller runs the same simulation,
   schedule, duration, safety rules, and metrics for a given scenario/seed.
