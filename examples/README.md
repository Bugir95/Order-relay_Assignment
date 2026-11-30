# Example outputs

`runtime_benchmark_smoke_results.csv` contains actual smoke-run output generated
while validating this implementation in a Linux environment with Python 3.13.5
(GIL enabled) and OpenJDK 21.0.12. It uses only 5 trace seconds, one
replication per load level, and `time_scale=0.001`. The free-threaded Python
rows are explicitly marked skipped because the available interpreter had
`Py_GIL_DISABLED=0`. These tiny smoke measurements are **not** the assignment's
90-run experiment and must not be used to draw performance conclusions.


This is a historical smoke output from the earlier load-level setup (1.5, 3.0, and 4.5 requests/second). It is retained as an example of output format only; it is not evidence for the current baseline/1.5×/2× workload matrix.
