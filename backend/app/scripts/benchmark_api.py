"""Run a bounded, read-only local API benchmark."""

import argparse
import getpass
import json
import math
import os

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from statistics import mean
from time import perf_counter
from urllib.parse import urlsplit

import httpx


ALLOWED_PATHS = frozenset({
    "/api/v1/health/live",
    "/api/v1/health/ready",
    "/api/v1/auth/me",
    "/api/v1/complaints",
    "/api/v1/notifications",
    "/api/v1/notifications/unread-count",
    "/api/v1/admin/analytics/overview",
})


PUBLIC_PATHS = frozenset({
    "/api/v1/health/live",
    "/api/v1/health/ready",
})


@dataclass(frozen=True)
class RequestResult:

    duration_ms: float

    status_code: int | None


def percentile(
    values: list[float],
    percentage: float,
) -> float:

    if not values:

        raise ValueError(
            "At least one observation is required."
        )

    if not 0 < percentage <= 100:

        raise ValueError(
            "Percentile must be between 0 and 100."
        )

    ordered = sorted(values)

    rank = math.ceil(
        percentage / 100 * len(ordered)
    )

    return ordered[rank - 1]


def summarize(
    results: list[RequestResult],
    elapsed_seconds: float,
) -> dict:

    if not results:

        raise ValueError(
            "No benchmark results available."
        )

    if elapsed_seconds <= 0:

        raise ValueError(
            "Elapsed time must be positive."
        )

    successful = [
        result

        for result in results

        if (
            result.status_code is not None
            and 200 <= result.status_code < 300
        )
    ]

    durations = [
        result.duration_ms
        for result in successful
    ]

    total = len(results)

    success_count = len(successful)

    failed_count = total - success_count

    status_counts = Counter(
        str(result.status_code)

        if result.status_code is not None

        else "connection_error"

        for result in results
    )

    latency = {
        "min": None,
        "mean": None,
        "p50": None,
        "p95": None,
        "p99": None,
        "max": None,
    }

    if durations:

        latency = {
            "min": round(
                min(durations),
                2,
            ),

            "mean": round(
                mean(durations),
                2,
            ),

            "p50": round(
                percentile(durations, 50),
                2,
            ),

            "p95": round(
                percentile(durations, 95),
                2,
            ),

            "p99": round(
                percentile(durations, 99),
                2,
            ),

            "max": round(
                max(durations),
                2,
            ),
        }

    return {
        "total_requests": total,

        "successful_requests": success_count,

        "failed_requests": failed_count,

        "error_rate_percent": round(
            failed_count / total * 100,
            2,
        ),

        "elapsed_seconds": round(
            elapsed_seconds,
            3,
        ),

        "throughput_rps": round(
            success_count / elapsed_seconds,
            2,
        ),

        "attempted_requests_per_second": round(
            total / elapsed_seconds,
            2,
        ),

        "latency_ms": latency,

        "status_counts": dict(
            status_counts
        ),
    }


def build_url(
    base_url: str,
    path: str,
) -> str:

    parsed = urlsplit(
        base_url
    )

    if (
        parsed.scheme != "http"

        or parsed.hostname not in {
            "localhost",
            "127.0.0.1",
            "::1",
        }

        or parsed.username is not None

        or parsed.password is not None

        or parsed.path not in ("", "/")

        or parsed.query

        or parsed.fragment
    ):

        raise ValueError(
            "Benchmark base URL must be a "
            "local HTTP server."
        )

    # Accessing port also validates its value.
    _ = parsed.port

    if path not in ALLOWED_PATHS:

        raise ValueError(
            "Endpoint is not approved for benchmarking."
        )

    return (
        base_url.rstrip("/")
        + path
    )


def execute_request(
    client: httpx.Client,
    url: str,
) -> RequestResult:

    started = perf_counter()

    status_code = None

    try:

        response = client.get(url)

        status_code = response.status_code

    except httpx.RequestError:

        # Do not expose connection details,
        # credentials or internal exceptions.

        status_code = None

    duration_ms = (
        perf_counter() - started
    ) * 1000

    return RequestResult(
        duration_ms=duration_ms,
        status_code=status_code,
    )


def benchmark(
    client: httpx.Client,
    url: str,
    requests: int,
    concurrency: int,
) -> dict:

    if not 1 <= requests <= 10_000:

        raise ValueError(
            "Requests must be between 1 and 10000."
        )

    if not 1 <= concurrency <= 100:

        raise ValueError(
            "Concurrency must be between 1 and 100."
        )

    if concurrency > requests:

        raise ValueError(
            "Concurrency cannot exceed request count."
        )

    def send_request(_):

        return execute_request(
            client,
            url,
        )

    started = perf_counter()

    with ThreadPoolExecutor(
        max_workers=concurrency,
    ) as executor:

        results = list(
            executor.map(
                send_request,
                range(requests),
            )
        )

    elapsed = (
        perf_counter() - started
    )

    summary = summarize(
        results,
        elapsed,
    )

    return {
        "url": url,

        "concurrency": concurrency,

        **summary,
    }


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Run a read-only local CivicAI "
            "API performance benchmark."
        ),
    )

    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
    )

    parser.add_argument(
        "--path",
        choices=sorted(ALLOWED_PATHS),
        default="/api/v1/health/live",
    )

    parser.add_argument(
        "--requests",
        type=int,
        default=200,
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
    )

    args = parser.parse_args()

    if not 1 <= args.requests <= 10_000:

        parser.error(
            "Requests must be between 1 and 10000."
        )

    if not 1 <= args.concurrency <= 100:

        parser.error(
            "Concurrency must be between 1 and 100."
        )

    if args.concurrency > args.requests:

        parser.error(
            "Concurrency cannot exceed request count."
        )

    if not 0 < args.timeout <= 60:

        parser.error(
            "Timeout must be between 0 and 60 seconds."
        )

    try:

        url = build_url(
            args.base_url,
            args.path,
        )

    except ValueError as exc:

        parser.error(str(exc))

    headers = {
        "Accept": "application/json",
    }

    if args.path not in PUBLIC_PATHS:

        token = os.environ.get(
            "CIVICAI_BENCHMARK_TOKEN",
            "",
        ).strip()

        if not token:

            try:

                token = getpass.getpass(
                    "Enter CivicAI access token: "
                ).strip()

            except (EOFError, KeyboardInterrupt):

                parser.error(
                    "An access token is required."
                )

        if not token:

            parser.error(
                "An access token is required."
            )

        headers["Authorization"] = (
            f"Bearer {token}"
        )

    limits = httpx.Limits(
        max_connections=args.concurrency,

        max_keepalive_connections=(
            args.concurrency
        ),
    )

    with httpx.Client(
        headers=headers,

        timeout=args.timeout,

        limits=limits,

        follow_redirects=False,

        trust_env=False,
    ) as client:

        report = benchmark(
            client=client,

            url=url,

            requests=args.requests,

            concurrency=args.concurrency,
        )

    print(
        json.dumps(
            report,
            indent=2,
        )
    )

    if report["failed_requests"] > 0:

        raise SystemExit(1)


if __name__ == "__main__":

    main()