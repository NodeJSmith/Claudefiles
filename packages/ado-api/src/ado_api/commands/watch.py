"""Watch builds through to completion.

``cmd_builds_watch`` follows one stage, reusing the stage-polling infrastructure from
``retry_stage`` for raw build IDs (post-approve watching, where there are no
pre-existing RetryRecord objects). ``cmd_builds_wait`` follows the whole build and,
when it fails, names the steps that failed. Both stop once every build they're still
following is parked on an approval, unless told to poll through approvals.
"""

import sys
import time
from typing import Any

from ado_api.az_client import ADO_API_VERSION, AdoApiError, AdoContext, call_ado_api
from ado_api.commands.builds import fetch_timeline, is_failed_leaf
from ado_api.commands.retry_stage import (
    DEFAULT_STAGE,
    DEFAULT_WATCH_INTERVAL,
    DEFAULT_WATCH_TIMEOUT,
    MAX_CONSECUTIVE_FAILURES,
    RetryRecord,
    RetryStatus,
    WatchRecord,
    WatchResult,
    approval_hint,
    fetch_build_refs,
    watch_stages,
)
from ado_api.commands.superseded import parked_gate_stage
from ado_api.exit_codes import EXIT_API_ERROR, EXIT_AWAITING_APPROVAL, EXIT_FAILURE
from ado_api.formatting import Record, json_output, print_table

_WAIT_HEADERS = ("BUILD", "PIPELINE", "STATUS", "RESULT", "FAILED_STEPS")
# A missing build (404) or a PAT without access (401/403) never resolves by polling again.
_UNRECOVERABLE_HTTP_CODES = frozenset({401, 403, 404})
# The statuses wait records when ADO never told it the build's state.
LOOKUP_FAILED = "lookup_failed"
UNKNOWN = "unknown"
AWAITING_APPROVAL = WatchResult.AWAITING_APPROVAL.value
_UNREADABLE_WAIT_STATUSES = frozenset({LOOKUP_FAILED, UNKNOWN})


class FailedStep(Record):
    """A failing leaf step: its name, log, and the issues ADO extracted."""

    name: str
    log_id: int | None
    issues: list[str]


class BuildWaitRecord(Record):
    """One build's state when ``wait`` stopped following it.

    ``status`` is ADO's build status: ``completed`` unless the wait timed out,
    ``awaiting_approval`` when it stopped because the build is parked on an approval (at
    ``approval_stage``), ``lookup_failed`` after a 401/403/404 or repeated lookup errors, or
    ``unknown`` if every lookup of the build failed. ``result`` is set once completed.
    """

    build_id: int
    pipeline_name: str
    status: str
    result: str | None = None
    approval_stage: str | None = None
    failed_steps: list[FailedStep] = []

    @property
    def succeeded(self) -> bool:
        return self.status == "completed" and self.result == "succeeded"


def cmd_builds_watch(
    ctx: AdoContext,
    build_ids: list[int],
    *,
    stage: str = DEFAULT_STAGE,
    interval: int = DEFAULT_WATCH_INTERVAL,
    timeout_minutes: int = DEFAULT_WATCH_TIMEOUT,
    quiet: bool = False,
    through_approvals: bool = False,
) -> list[WatchRecord]:
    """Watch *build_ids*' stage through to a terminal state, or until every one is parked on an approval.

    A build that couldn't be looked up comes back as an ``error`` record. Output formatting and
    exit-code decisions are the caller's responsibility.
    """
    return watch_builds(
        ctx,
        {build_id: stage for build_id in build_ids},
        interval=interval,
        timeout_minutes=timeout_minutes,
        quiet=quiet,
        through_approvals=through_approvals,
    )


def watch_builds(
    ctx: AdoContext,
    stages: dict[int, str],
    *,
    interval: int = DEFAULT_WATCH_INTERVAL,
    timeout_minutes: int = DEFAULT_WATCH_TIMEOUT,
    quiet: bool = False,
    through_approvals: bool = False,
) -> list[WatchRecord]:
    """Watch each build in *stages* at its own stage; see ``cmd_builds_watch``."""
    refs = fetch_build_refs(ctx, list(stages))
    unresolved = [
        WatchRecord(
            build_id=ref.build_id,
            pipeline_name=ref.pipeline_name,
            stage=stages[ref.build_id],
            result=WatchResult.ERROR,
            stage_state="error",
            stage_result="build lookup failed",
        )
        for ref in refs
        if not ref.resolved
    ]
    executed = [
        RetryRecord(
            build_id=ref.build_id,
            pipeline_name=ref.pipeline_name,
            stage=stages[ref.build_id],
            status=RetryStatus.QUEUED,
        )
        for ref in refs
        if ref.resolved
    ]

    if not executed:
        if not unresolved:
            print("No builds to watch.", file=sys.stderr)
        return unresolved

    return unresolved + watch_stages(
        ctx,
        executed,
        interval=interval,
        timeout_minutes=timeout_minutes,
        quiet=quiet,
        through_approvals=through_approvals,
    )


def _get_build(ctx: AdoContext, build_id: int) -> dict[str, Any]:
    url = f"{ctx.config.base_url}/_apis/build/builds/{build_id}?api-version={ADO_API_VERSION}"
    return call_ado_api("GET", url, pat=ctx.pat)


def _failed_steps(ctx: AdoContext, build_id: int) -> list[FailedStep]:
    records = fetch_timeline(ctx, build_id)
    return [
        FailedStep(
            name=str(r.get("name", "")),
            log_id=(r.get("log") or {}).get("id"),
            issues=[str(i.get("message") or "") for i in r.get("issues") or [] if i.get("type") == "error"],
        )
        for r in records
        if is_failed_leaf(r, records)
    ]


def _wait_record(ctx: AdoContext, build: dict[str, Any]) -> BuildWaitRecord:
    build_id = int(build["id"])
    record = BuildWaitRecord(
        build_id=build_id,
        pipeline_name=str((build.get("definition") or {}).get("name", "")),
        status=str(build.get("status", "")),
        result=build.get("result"),
    )
    if record.status != "completed" or record.succeeded:
        return record
    try:
        return record.model_copy(update={"failed_steps": _failed_steps(ctx, build_id)})
    except AdoApiError as exc:
        # The build's result is known; only the step detail is missing, so don't keep polling.
        print(f"  {build_id}: couldn't fetch failing steps — {exc}", file=sys.stderr)
        return record


def _gate_stage_or_none(ctx: AdoContext, build_id: int) -> str | None:
    """The stage whose approval the build is parked on; None if none, if a job is running, or if the lookup fails."""
    try:
        return parked_gate_stage(ctx, build_id)
    except AdoApiError:
        return None


def cmd_builds_wait(
    ctx: AdoContext,
    build_ids: list[int],
    *,
    interval: int = DEFAULT_WATCH_INTERVAL,
    timeout_minutes: int = DEFAULT_WATCH_TIMEOUT,
    quiet: bool = False,
    through_approvals: bool = False,
) -> list[BuildWaitRecord]:
    """Poll each build until it completes, the timeout passes, or every unfinished one is parked on an approval.

    Builds still running at the deadline come back with their in-progress status, and builds
    parked on an approval as ``awaiting_approval``, since they won't move until a person
    approves them; *through_approvals* keeps polling them instead. Lookups that error are
    retried on the next poll, so a transient API failure doesn't end the wait. A 401/403/404, or
    ``MAX_CONSECUTIVE_FAILURES`` failed lookups of one build in a row (a bad PAT can answer with an
    HTML page and no status), ends it as ``lookup_failed``. Output and exit codes are the caller's
    responsibility.
    """
    pending = list(dict.fromkeys(build_ids))
    done: dict[int, BuildWaitRecord] = {}
    last: dict[int, BuildWaitRecord] = {}
    gates: dict[int, str | None] = {}
    failures: dict[int, int] = {}
    deadline = time.monotonic() + timeout_minutes * 60

    if not quiet:
        print(
            f"Waiting on {len(pending)} build(s)... (poll every {interval}s, timeout {timeout_minutes}m)",
            file=sys.stderr,
        )

    try:
        while True:
            for build_id in pending:
                try:
                    record = _wait_record(ctx, _get_build(ctx, build_id))
                except AdoApiError as exc:
                    # What the build was waiting on is unknown until it's read again.
                    gates.pop(build_id, None)
                    failures[build_id] = failures.get(build_id, 0) + 1
                    give_up = (
                        exc.status_code in _UNRECOVERABLE_HTTP_CODES or failures[build_id] >= MAX_CONSECUTIVE_FAILURES
                    )
                    if not give_up:
                        print(f"  {build_id}: lookup failed, will retry — {exc}", file=sys.stderr)
                        continue
                    print(f"  {build_id}: lookup failed {failures[build_id]}x, not retrying — {exc}", file=sys.stderr)
                    done[build_id] = BuildWaitRecord(build_id=build_id, pipeline_name="?", status=LOOKUP_FAILED)
                    continue
                failures.pop(build_id, None)
                if not quiet and build_id not in last and record.status != "completed":
                    print(f"  {record.pipeline_name} ({build_id}): {record.status}", file=sys.stderr)
                last[build_id] = record
                if record.status == "completed":
                    done[build_id] = record
                    if not quiet:
                        print(f"  {record.pipeline_name} ({build_id}): {record.result}", file=sys.stderr)
                    continue
                gate = _gate_stage_or_none(ctx, build_id)
                if gate is not None and gates.get(build_id) != gate and not quiet:
                    print(f"  {record.pipeline_name} ({build_id}): {approval_hint(build_id, gate)}", file=sys.stderr)
                gates[build_id] = gate
            pending = [b for b in pending if b not in done]
            if not through_approvals and pending and all(b in last and gates.get(b) for b in pending):
                for b in pending:
                    done[b] = last[b].model_copy(update={"status": AWAITING_APPROVAL, "approval_stage": gates[b]})
                break
            if not pending or time.monotonic() + interval > deadline:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nInterrupted — reporting partial results.", file=sys.stderr)

    return [
        done.get(b) or last.get(b) or BuildWaitRecord(build_id=b, pipeline_name="?", status=UNKNOWN)
        for b in dict.fromkeys(build_ids)
    ]


def wait_exit_code(records: list[BuildWaitRecord]) -> int:
    """5 if a build couldn't be read, 1 if a build didn't succeed, 6 if one is awaiting approval, else 0."""
    if any(r.status in _UNREADABLE_WAIT_STATUSES for r in records):
        return EXIT_API_ERROR
    if any(not r.succeeded and r.status != AWAITING_APPROVAL for r in records):
        return EXIT_FAILURE
    if any(r.status == AWAITING_APPROVAL for r in records):
        return EXIT_AWAITING_APPROVAL
    return 0


def report_wait(records: list[BuildWaitRecord], *, as_json: bool) -> None:
    """Print the final table (or JSON), then the log command for each failed step."""
    if as_json:
        json_output(records)
        return

    rows = [
        (
            str(r.build_id),
            r.pipeline_name,
            r.status,
            r.result or "-",
            ", ".join(step.name for step in r.failed_steps) or "-",
        )
        for r in records
    ]
    print_table(rows, headers=_WAIT_HEADERS)
    for r in records:
        for step in r.failed_steps:
            for issue in step.issues:
                print(f"  {r.build_id} {step.name}: {issue}", file=sys.stderr)
        if r.failed_steps:
            print(f"  Full log: ado-api logs read {r.build_id} --failed", file=sys.stderr)
        if r.approval_stage:
            print(f"  {r.pipeline_name} ({r.build_id}): {approval_hint(r.build_id, r.approval_stage)}", file=sys.stderr)
