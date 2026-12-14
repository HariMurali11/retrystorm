import argparse

from .sim import Config, simulate


def main(argv=None):
    p = argparse.ArgumentParser(prog="retrystorm")
    p.add_argument("--rate", type=float, default=70)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--backoff", type=float, default=0)
    p.add_argument("--budget", type=float)
    p.add_argument("--breaker", type=float)
    p.add_argument("--drop-expired", action="store_true")
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    config = Config(rate=a.rate, retries=a.retries, backoff=a.backoff, budget=a.budget,
                    breaker=a.breaker, drop_expired=a.drop_expired)
    result = simulate(config, a.seed)
    recovery = result.recovery_seconds(config)
    print(f"attempts per request: {result.amplification:.2f}")
    print(f"success rate:         {result.succeeded / result.offered:.1%}")
    print("recovered after:      " + ("never" if recovery is None else f"{recovery}s"))


if __name__ == "__main__":
    main()
