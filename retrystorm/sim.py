"""Discrete-event simulation of one service: c workers, a FIFO queue, impatient clients."""
import heapq
import math
import random
from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    rate: float = 70.0            # new requests per second (Poisson)
    workers: int = 10
    service: float = 0.1          # mean service time, seconds (exponential)
    timeout: float = 1.0          # client gives up after this long
    retries: int = 3              # extra attempts per request
    duration: float = 120.0
    slow_from: float = 30.0       # trigger: service is slower in [slow_from, slow_to)
    slow_to: float = 40.0
    slow_factor: float = 5.0
    backoff: float = 0.0          # base of full-jitter exponential backoff; 0 = retry at once
    budget: float | None = None   # retries allowed per first attempt (token bucket)
    breaker: float | None = None  # stop retrying while the recent timeout ratio exceeds this
    drop_expired: bool = False    # server skips work whose client has already given up
    queue_limit: int | None = None


@dataclass
class Result:
    goodput: list = field(default_factory=list)   # successes per second, by second
    offered: int = 0                              # new requests
    attempts: int = 0
    succeeded: int = 0
    waits: list = field(default_factory=list)     # queue wait of each started attempt

    @property
    def amplification(self):
        return self.attempts / self.offered if self.offered else 0.0

    def recovery_seconds(self, config, healthy=0.9, window=5):
        """Seconds after the trigger ends until a `window`-second average is healthy, or None."""
        start = int(config.slow_to)
        for second in range(start, len(self.goodput) - window + 1):
            if sum(self.goodput[second:second + window]) / window >= healthy * config.rate:
                return second - start
        return None


def simulate(config, seed=0):
    rng = random.Random(seed)
    events, order = [], 0
    queue, busy = deque(), 0
    result = Result(goodput=[0] * int(config.duration))
    done = set()           # attempts the client has stopped waiting for
    succeeded = set()
    tokens = 10.0
    recent = deque(maxlen=100)  # True for each recent attempt that timed out

    def push(time, kind, data):
        nonlocal order
        order += 1
        heapq.heappush(events, (time, order, kind, data))

    def send(now, request, attempt):
        result.attempts += 1
        key = (request, attempt)
        if config.queue_limit is not None and len(queue) >= config.queue_limit:
            push(now, "timeout", key)      # rejected straight away
            return
        queue.append((key, now))
        push(now + config.timeout, "timeout", key)

    def start_work(now):
        nonlocal busy
        while busy < config.workers and queue:
            key, arrived = queue.popleft()
            if config.drop_expired and key in done:
                continue
            busy += 1
            result.waits.append(now - arrived)
            slow = config.slow_from <= now < config.slow_to
            mean = config.service * (config.slow_factor if slow else 1.0)
            push(now + rng.expovariate(1 / mean), "finish", key)

    push(rng.expovariate(config.rate), "arrive", 0)
    while events:
        now, _, kind, data = heapq.heappop(events)
        if now >= config.duration:
            break
        if kind == "arrive":
            result.offered += 1
            if config.budget is not None:
                tokens = min(10.0, tokens + config.budget)
            send(now, data, 0)
            push(now + rng.expovariate(config.rate), "arrive", data + 1)
        elif kind == "retry":
            send(now, *data)
        elif kind == "finish":
            busy -= 1
            request = data[0]
            if data not in done:           # the client is still waiting
                done.add(data)
                recent.append(False)
                if request not in succeeded:
                    succeeded.add(request)
                    result.succeeded += 1
                    result.goodput[int(now)] += 1
        elif kind == "timeout" and data not in done:
            done.add(data)
            recent.append(True)
            request, attempt = data
            if attempt >= config.retries:
                pass
            elif config.breaker is not None and sum(recent) / len(recent) > config.breaker:
                pass
            elif config.budget is not None and tokens < 1:
                pass
            else:
                if config.budget is not None:
                    tokens -= 1
                pause = rng.uniform(0, config.backoff * 2 ** attempt) if config.backoff else 0.0
                push(now + pause, "retry", (request, attempt + 1))
        start_work(now)
    return result


def erlang_c_wait(rate, service, workers):
    """Mean queue wait of an M/M/c system, used to validate the simulator."""
    load = rate * service
    rho = load / workers
    if rho >= 1:
        return math.inf
    tail = load ** workers / math.factorial(workers) / (1 - rho)
    head = sum(load ** k / math.factorial(k) for k in range(workers))
    return tail / (head + tail) / (workers / service - rate)
