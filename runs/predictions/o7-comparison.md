# O7 comparison prediction before q100/q50
Calibrated R=152 rps from CPU cost in review/o7/calibration.json. Expected average about0.4core at unchanged synthetic input. Compare100% vs50% without restarting worker. Predict larger throttled-period ratio and tail latency at50%, but measured magnitude is workload-dependent. Both use two30s phases and same input, one worker,CPU1,MemoryMax512M.
