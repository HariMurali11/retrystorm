| policy | 50% load: success, recovery | 70% load: success, recovery | 85% load: success, recovery |
|---|---|---|---|
| no retries | 87%, 5s | 81%, 14s | 53%, 46s |
| naive retries | 25%, stuck in 5/5 | 25%, stuck in 5/5 | 25%, stuck in 5/5 |
| backoff + jitter | 25%, stuck in 5/5 | 25%, stuck in 5/5 | 25%, stuck in 5/5 |
| retry budget 10% | 86%, 7s | 74%, 21s | 25%, stuck in 4/5 |
| circuit breaker | 86%, 7s | 80%, 15s | 54%, 46s |
| server drops expired | 41%, stuck in 3/5 | 31%, stuck in 5/5 | 29%, stuck in 5/5 |
