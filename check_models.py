"""Check the study model bundle without reading participant data. Offline unless --run."""
import argparse
import json

import httpx

from app import config as cfg, providers
from score import RULE, parse

EXAMPLE = (
    "I went to a busy market last Saturday.",
    "I was looking for some bread.",
    "I passed a stand that sold apples.",
    "I bought two apples on the way home.",
    "I had an apple after lunch.",
)


def check(provider, model):
    history, transcript = [], []
    for turn, message in enumerate(EXAMPLE, 1):
        history.append({"role": "user", "content": message})
        reply, actual, meta = providers.generate(
            provider, model, history, cfg.system_prompt("busy_setting", turn))
        history.append({"role": "assistant", "content": reply})
        transcript.append({"participant": message, "assistant": reply})
        print(provider, "turn", turn, actual or "unreported", meta["provider_ms"], "ms")
    result, actual, meta = providers.generate(
        provider, model, [{"role": "user", "content": json.dumps([transcript])}], RULE, scoring=True)
    parse(result)
    print(provider, "scoring OK", actual or "unreported", meta["provider_ms"], "ms")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Live mode only. Up to six paid text requests per provider.")
    args = parser.parse_args()
    print(cfg.STUDY["version"], cfg.MODE)
    for name, model in cfg.MODELS.items():
        print(name, model, "key present" if providers.key_configured(name) else "key missing")
    if not args.run:
        print("Offline configuration only. No requests made.")
        return 0
    if cfg.PREVIEW or not all(providers.key_configured(p) for p in cfg.MODELS):
        print("Live configuration and four keys required. No requests made.")
        return 1
    failures = 0
    for name, model in cfg.MODELS.items():
        try:
            check(name, model)
        except httpx.HTTPStatusError as error:
            print(name, "failed HTTP", error.response.status_code)
            failures += 1
        except (httpx.RequestError, KeyError, IndexError, TypeError, ValueError) as error:
            print(name, "failed", type(error).__name__)
            failures += 1
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
