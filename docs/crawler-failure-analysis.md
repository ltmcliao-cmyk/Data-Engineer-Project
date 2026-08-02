# Crawler Failure Analysis

This document records two crawler failures observed during scheduled Cloud Run
Jobs. It is a troubleshooting record for a proof of concept, not a claim that
the crawler is production-ready or that the failures have already been fixed.

## Execution Summary

| Run date | Collection result | Pipeline result |
| --- | --- | --- |
| 2026-05-17 | Successfully captured the API request context and fetched 10 pages. | Cleaned 126 unique jobs and selected 18 data-engineering jobs. |
| 2026-05-18 | Captured headers and cookies, but the first `requests` call received HTTP 403. | Collection stopped, but downstream stages processed the latest existing 2026-05-17 data and the container exited with code 0. |
| 2026-05-27 | Did not obtain the expected API headers before collection began. | `fetch_page()` raised `Exception: 還沒拿 headers`, so the job failed. |

The successful 2026-05-17 run is useful as a baseline: the same deployment can
work, while the target site's runtime behavior and access controls can still
make later runs intermittent.

## Failure 1: API Headers Were Not Captured

Sanitized log excerpt:

```text
開始攔截 API...
正在擷取第 1 頁...
Traceback (most recent call last):
  File "/app/src/collector.py", line 83, in fetch_page
    raise Exception("還沒拿 headers")
Exception: 還沒拿 headers
```

The collector listens for a response whose URL contains
`/jobs/search/api/jobs`. It scrolls the page eight times and waits 500 ms after
each scroll. If no matching response is captured, `intercept_auth_headers()`
returns `False` and leaves `self.headers` empty.

`main.py` does not inspect that return value and calls `fetch_all()`
unconditionally. The first call to `fetch_page()` therefore raises the
exception shown above.

The logs prove that the required headers were unavailable. They do not prove
why the browser failed to capture the API response. Possible causes include a
site/API change, slower page behavior, a challenge page, or a transient network
condition. The response callback also suppresses its own exceptions, so the
current logs cannot distinguish these cases.

## Failure 2: HTTP 403 From the Job API

Sanitized log excerpt:

```text
抓到 API response
headers + cookies 完成
正在擷取第 1 頁...
page 1 failed: 403
第 1 頁回傳空值，停止抓取。
```

This run reached a different failure stage. Playwright successfully captured
browser headers and cookies, but the later `requests.get()` call was refused by
the server with HTTP 403.

HTTP 403 confirms that the server understood the request but declined to serve
it. A likely explanation is an access-control or anti-automation decision based
on session state, request characteristics, request rate, or the Cloud Run exit
IP. This remains an inference because the current implementation logs only the
status code and discards the response body and diagnostic headers.

## False-Success and Stale-Data Risk

The 403 path returns `None` instead of raising an exception. `fetch_all()` then
stops collection normally, allowing the cleaner and filter stages to run.

Because the cleaner selects the latest existing Raw date directory when no date
is supplied, the failed 2026-05-18 run selected the previous 2026-05-17 data.
The logs consequently showed 126 cleaned jobs, 18 filtered jobs, and a normal
container exit even though no new data had been collected.

This is an important pipeline reliability issue: a successful process exit does
not necessarily mean that the current run produced fresh data.

## Production Improvements Identified

These improvements are intentionally documented as future work and are not
implemented in the current POC:

- Stop immediately when header interception fails.
- Raise a non-zero process error for failed collection instead of returning
  `None`.
- Record sanitized response diagnostics for rejected requests.
- Require Raw files for the current run date before starting downstream stages.
- Add freshness and row-count data-quality checks.
- Add bounded retry/backoff for transient failures, monitoring, and alerting.
- Keep API requests in a consistent browser session when required by the target
  site's access controls.

## Portfolio Interpretation

These failures are included as engineering evidence, not as successful output.
They demonstrate how a locally working crawler can behave differently under
scheduled cloud execution and why production data pipelines need explicit
failure propagation, freshness checks, and observability.
