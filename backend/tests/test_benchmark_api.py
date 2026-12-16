import httpx
import pytest

from backend.app.scripts.benchmark_api import (
    RequestResult,
    percentile,
    summarize,
    build_url,
    execute_request,
    benchmark,
)


def test_percentile_uses_nearest_rank():

    values = [
        50.0,
        10.0,
        30.0,
        20.0,
        40.0,
    ]

    assert percentile(values, 50) == 30.0

    assert percentile(values, 95) == 50.0

    assert percentile(values, 99) == 50.0


def test_percentile_rejects_empty_values():

    with pytest.raises(ValueError):

        percentile([], 95)


@pytest.mark.parametrize(
    "percentage",
    [0, 101],
)
def test_invalid_percentile_is_rejected(
    percentage,
):

    with pytest.raises(ValueError):

        percentile(
            [10.0, 20.0],
            percentage,
        )


def test_summary_with_successful_requests():

    results = [
        RequestResult(10.0, 200),

        RequestResult(20.0, 200),

        RequestResult(30.0, 200),

        RequestResult(40.0, 200),
    ]

    report = summarize(
        results,
        elapsed_seconds=2.0,
    )

    assert report["total_requests"] == 4

    assert report["successful_requests"] == 4

    assert report["failed_requests"] == 0

    assert report["error_rate_percent"] == 0.0

    assert report["throughput_rps"] == 2.0

    assert report["latency_ms"]["mean"] == 25.0

    assert report["latency_ms"]["p50"] == 20.0

    assert report["latency_ms"]["p95"] == 40.0

    assert report["latency_ms"]["p99"] == 40.0


def test_summary_counts_http_and_connection_failures():

    results = [
        RequestResult(10.0, 200),

        RequestResult(20.0, 500),

        RequestResult(30.0, None),

        RequestResult(40.0, 403),
    ]

    report = summarize(
        results,
        elapsed_seconds=2.0,
    )

    assert report["total_requests"] == 4

    assert report["successful_requests"] == 1

    assert report["failed_requests"] == 3

    assert report["error_rate_percent"] == 75.0

    assert report["throughput_rps"] == 0.5

    assert report[
        "attempted_requests_per_second"
    ] == 2.0

    assert report["status_counts"] == {
        "200": 1,
        "500": 1,
        "connection_error": 1,
        "403": 1,
    }

    # Failed request durations must not affect
    # successful-response latency statistics.

    assert report["latency_ms"]["mean"] == 10.0


def test_summary_handles_no_successful_requests():

    results = [
        RequestResult(100.0, 503),

        RequestResult(200.0, None),
    ]

    report = summarize(
        results,
        elapsed_seconds=1.0,
    )

    assert report["successful_requests"] == 0

    assert report["failed_requests"] == 2

    assert report["error_rate_percent"] == 100.0

    assert report["throughput_rps"] == 0.0

    assert report["latency_ms"]["mean"] is None

    assert report["latency_ms"]["p95"] is None

    assert report["latency_ms"]["p99"] is None


def test_summary_rejects_invalid_elapsed_time():

    with pytest.raises(ValueError):

        summarize(
            [RequestResult(10.0, 200)],
            elapsed_seconds=0,
        )


def test_build_url_accepts_local_endpoint():

    url = build_url(
        "http://127.0.0.1:8000/",
        "/api/v1/health/live",
    )

    assert url == (
        "http://127.0.0.1:8000"
        "/api/v1/health/live"
    )


@pytest.mark.parametrize(
    "base_url",
    [
        "https://example.com",

        "http://192.0.2.1:8000",

        "http://user:password@localhost:8000",

        "http://localhost:8000?secret=value",
    ],
)
def test_build_url_rejects_unsafe_base_urls(
    base_url,
):

    with pytest.raises(ValueError):

        build_url(
            base_url,
            "/api/v1/health/live",
        )


def test_build_url_rejects_unapproved_endpoint():

    with pytest.raises(ValueError):

        build_url(
            "http://127.0.0.1:8000",
            "/api/v1/auth/login",
        )


def test_execute_request_handles_connection_failure():

    def handler(request):

        raise httpx.ConnectError(
            "Simulated connection failure",
            request=request,
        )

    transport = httpx.MockTransport(
        handler
    )

    with httpx.Client(
        transport=transport,
    ) as client:

        result = execute_request(
            client,
            (
                "http://localhost:8000"
                "/api/v1/health/live"
            ),
        )

    assert result.status_code is None

    assert result.duration_ms >= 0


def test_concurrent_benchmark_collects_all_requests():

    def handler(request):

        assert request.method == "GET"

        assert request.url.path == (
            "/api/v1/health/live"
        )

        return httpx.Response(
            status_code=200,

            json={
                "status": "alive",
            },
        )

    transport = httpx.MockTransport(
        handler
    )

    with httpx.Client(
        transport=transport,
    ) as client:

        report = benchmark(
            client=client,

            url=(
                "http://localhost:8000"
                "/api/v1/health/live"
            ),

            requests=20,

            concurrency=4,
        )

    assert report["concurrency"] == 4

    assert report["total_requests"] == 20

    assert report["successful_requests"] == 20

    assert report["failed_requests"] == 0

    assert report["status_counts"] == {
        "200": 20,
    }

    assert report["latency_ms"]["p95"] >= 0


@pytest.mark.parametrize(
    "requests, concurrency",
    [
        (0, 1),

        (10, 0),

        (5, 10),
    ],
)
def test_invalid_benchmark_configuration(
    requests,
    concurrency,
):

    with httpx.Client() as client:

        with pytest.raises(ValueError):

            benchmark(
                client=client,

                url=(
                    "http://localhost:8000"
                    "/api/v1/health/live"
                ),

                requests=requests,

                concurrency=concurrency,
            )