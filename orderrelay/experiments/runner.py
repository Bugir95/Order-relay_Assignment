"""Run workloads, replications and parameter studies.

Owner: Coder 3.
TODO:
- Support end_time, warm-up cutoff and at least 10 independent replications.
- Support deterministic seeds and paired/common random-number streams.
- Implement OFAT and/or factorial screening as selected by the team.
- Vary study factors only after their definitions and ranges are confirmed.
- Report mean, standard deviation and 95% confidence interval.
- Save raw replication data and configuration alongside summaries.
"""

def run_replications(config, scenario):
    raise NotImplementedError

def confidence_interval_95(values):
    raise NotImplementedError
