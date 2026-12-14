# retrystorm

A 10 second slowdown ends, but the service never comes back. This simulator shows why, and which retry policies prevent it.

When clients time out and retry, the server spends its time on work nobody is waiting for, which causes more timeouts. This is a *metastable failure*: the trigger is gone but the overload sustains itself.

## Quick start

    pip install -e .
    retrystorm --rate 70                  # naive retries: never recovers
    retrystorm --rate 70 --budget 0.1     # retry budget

## Model

Poisson arrivals, 10 workers with exponential service time (capacity 100 requests/s), one FIFO queue, a 1 s client timeout and up to 3 retries. From second 30 to 40 the service is 5x slower. The queue is checked against the Erlang C formula for M/M/c queues in the tests.

## Results

Median of 5 seeds. Success is the share of requests that got an answer in time. Recovery is the time after the slowdown until a 5 s average of goodput reaches 90% of the request rate.

| policy | 50% load: success, recovery | 70% load: success, recovery | 85% load: success, recovery |
|---|---|---|---|
| no retries | 87%, 5s | 81%, 14s | 53%, 46s |
| naive retries | 25%, stuck in 5/5 | 25%, stuck in 5/5 | 25%, stuck in 5/5 |
| backoff + jitter | 25%, stuck in 5/5 | 25%, stuck in 5/5 | 25%, stuck in 5/5 |
| retry budget 10% | 86%, 7s | 74%, 21s | 25%, stuck in 4/5 |
| circuit breaker | 86%, 7s | 80%, 15s | 54%, 46s |
| server drops expired | 41%, stuck in 3/5 | 31%, stuck in 5/5 | 29%, stuck in 5/5 |

![goodput](results/goodput.png)

The chart is one run at 70% load. Naive retries (solid) and backoff with jitter (dashed) both lie at zero.

What this shows:

- Backoff with jitter does not help here. New requests keep arriving however long old ones wait.
- A 10% retry budget helps at moderate load and is not enough at 85%.
- Dropping expired work on the server is not enough by itself while clients still send 4 attempts.

## Limitations

One server, independent requests, no load balancer or connection costs. Parameters are illustrative, so compare policies, not absolute numbers. The circuit breaker only stops retries, never first attempts.

## Further reading

Bronson et al., "Metastable Failures in Distributed Systems", HotOS 2021. Amazon Builders' Library, [Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter).

## Development

    pip install -e '.[dev]'
    ruff check .
    pytest

## License

MIT
