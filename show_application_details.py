"""Display live credit-risk deployment details from the Prefect API."""

import argparse
import asyncio
import sys
from uuid import UUID

from httpx import HTTPStatusError, RequestError
from prefect.client.orchestration import get_client
from prefect.client.schemas.filters import (
    FlowRunFilter, FlowRunFilterDeploymentId, FlowRunFilterStartTime)
from prefect.client.schemas.sorting import FlowRunSort
from prefect.exceptions import ObjectNotFound
from prefect.settings import PREFECT_API_URL


# The Prefect Cloud deployment documented in member_3_report.md.
DEFAULT_DEPLOYMENT_ID = UUID("137a6d11-45b8-4738-b7c2-c6ce5ebdaba8")


async def show_application_details(deployment_id: UUID) -> None:
    async with get_client() as client:
        deployment = await client.read_deployment(deployment_id)
        flow = await client.read_flow(deployment.flow_id)
        schedules = await client.read_deployment_schedules(deployment.id)
        runs = await client.read_flow_runs(
            flow_run_filter=FlowRunFilter(
                deployment_id=FlowRunFilterDeploymentId(any_=[deployment.id]),
                start_time=FlowRunFilterStartTime(is_null_=False)),
            sort=FlowRunSort.START_TIME_DESC,
            limit=1)

    print(f"Flow name: {flow.name}")
    print(f"Deployment name: {deployment.name}")
    status = deployment.status.value if deployment.status else "Unknown"
    print(f"Deployment status: {status}")
    if not schedules:
        print("Schedule: None configured")
    for entry in schedules:
        schedule = entry.schedule.model_dump()
        timing = schedule.get("cron") or schedule.get("interval") or schedule.get("rrule")
        timezone = schedule.get("timezone") or "API default"
        active = "active" if entry.active else "inactive"
        print(f"Schedule: {timing} ({timezone}, {active})")

    if runs:
        latest = runs[0]
        print(f"Most recent started run state: {latest.state_name or 'Unknown'}")
        print(f"Most recent run start time: {latest.start_time.isoformat()}")
    else:
        print("Most recent started run: None found")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--deployment-id",
        type=UUID,
        default=DEFAULT_DEPLOYMENT_ID,
        help="Prefect deployment UUID (defaults to the deployment in the Member 3 report)",
    )
    args = parser.parse_args()
    if not PREFECT_API_URL.value():
        parser.exit(1, "Set PREFECT_API_URL or run `prefect cloud login` first.\n")

    try:
        asyncio.run(show_application_details(args.deployment_id))
    except ObjectNotFound:
        print(
            "Prefect could not find the requested deployment or flow (HTTP 404).",
            file=sys.stderr,
        )
        return 1
    except HTTPStatusError as error:
        print(f"Prefect API request failed (HTTP {error.response.status_code}).", file=sys.stderr)
        return 1
    except RequestError:
        print("Could not reach the configured Prefect API.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
