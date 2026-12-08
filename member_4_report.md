# Credit risk assessment
Member 4 contribution to Assignment I — Built-in Prefect APIs (activities 3.1–3.3)

Member 4 retrieves deployment metadata and run history for the credit-risk data
pipeline from Prefect's built-in APIs. The scheduled flow is described in
[member_3_report.md](member_3_report.md).

## 3.1 Retrieve key application details

`show_application_details.py` uses the Prefect Python client to read the deployment
record, then uses the IDs it returns to query the flow, schedules, and run history.
The run-history request filters to the deployment, excludes runs with no start
time, sorts newest start time first, and returns one record.

| Method and workspace-relative path | Response fields used |
| --- | --- |
| `GET /deployments/{deployment_id}` | `id`, `name`, `status`, `flow_id` |
| `GET /flows/{flow_id}` | `name` |
| `GET /deployments/{deployment_id}/schedules` | `schedule.cron`, `schedule.timezone`, `active` |
| `POST /flow_runs/filter` | `state_name`, `start_time` |

Prefect uses `POST /flow_runs/filter` for a read-only query with a JSON filter.
[Prefect REST API reference](https://www.prefect.io/docs/v3/api-ref/rest-api)

## 3.2 Display application details

Install the project dependencies and select the workspace containing the deployment.

```bash
python -m pip install -r requirements.txt
prefect cloud login
python show_application_details.py
```

The script displays the flow name, deployment name and status, schedule and time
zone, and the latest started run's state and start time. It uses the deployment
ID documented by Member 3. Use `--deployment-id <uuid>` to inspect another deployment.
For a local Prefect server, set `PREFECT_API_URL=http://127.0.0.1:4200/api` and pass
the local deployment UUID with `--deployment-id`.

To reproduce the local setup, start `prefect server start` in one terminal. In a
second terminal, export the local `PREFECT_API_URL` and run `python prefect_flow.py`
to register and serve the deployment. Copy the deployment UUID from the local
dashboard. In a third terminal with the same API URL, wait for a scheduled run or
trigger one with the command below.

```bash
prefect deployment run 'Credit-risk data pipeline/credit-risk-every-two-minutes'
```

## 3.3 API testing and documentation

The following `curl` commands show how to repeat the checks against Prefect Cloud.
Set `PREFECT_API_URL` to the workspace API URL and `PREFECT_API_KEY` to the workspace
API token in the shell. Set `DEPLOYMENT_ID` to the target deployment UUID and use the
first response's `flow_id` for `FLOW_ID`. For a local server with default settings,
use its API URL and omit the authorization headers.

Get `PREFECT_API_URL` from workspace:
```
$ python
Python 3.13.5 | packaged by Anaconda, Inc. | (main, Jun 12 2025, 11:09:21) [Clang 14.0.6 ] on darwin
>>> 
>>> from prefect.settings import PREFECT_API_URL
>>> PREFECT_API_URL
<PREFECT_API_URL: typing.Optional[str]>
>>> print(PREFECT_API_URL)
https://api.prefect.cloud/api/accounts/8838c462-79b8-4c61-b389-1a88c59bb242/workspaces/f2cb09b1-869b-4746-8d48-d384c6dabff1
>>> exit()
$ PREFECT_API_URL
-bash: PREFECT_API_URL: command not found
$ PREFECT_API_URL=https://api.prefect.cloud/api/accounts/8838c462-79b8-4c61-b389-1a88c59bb242/workspaces/f2cb09b1-869b-4746-8d48-d384c6dabff1

```


```bash
curl -sS -i -H "Authorization: Bearer $PREFECT_API_KEY" \
  "$PREFECT_API_URL/deployments/$DEPLOYMENT_ID"

curl -sS -i -H "Authorization: Bearer $PREFECT_API_KEY" \
  "$PREFECT_API_URL/flows/$FLOW_ID"

curl -sS -i -H "Authorization: Bearer $PREFECT_API_KEY" \
  "$PREFECT_API_URL/deployments/$DEPLOYMENT_ID/schedules"

curl -sS -i -X POST -H "Authorization: Bearer $PREFECT_API_KEY" \
  -H "Content-Type: application/json" --data-binary @- \
  "$PREFECT_API_URL/flow_runs/filter" <<EOF
{
  "flow_runs": {
    "deployment_id": {"any_": ["$DEPLOYMENT_ID"]},
    "start_time": {"is_null_": false}
  },
  "sort": "START_TIME_DESC",
  "limit": 1
}
EOF

curl -sS -i -H "Authorization: Bearer $PREFECT_API_KEY" \
  "$PREFECT_API_URL/deployments/00000000-0000-0000-0000-000000000000"
```

### Verification and evidence

The requests below were verified against the Prefect Cloud deployment on
8 December 2026 using `curl`. The deployment's `flow_id` matched the flow response,
and the returned run belonged to the requested deployment and had a start time.

| Request | Expected HTTP status | Observed HTTP status | Sample response data |
| --- | --- | --- | --- |
| Read deployment | `200` | `200` | `name` was `credit-risk-every-two-minutes` and `status` was `READY`. |
| Read flow | `200` | `200` | `name` was `Credit-risk data pipeline`. |
| Read deployment schedules | `200` | `200` | `cron` was `*/2 * * * *`, `active` was `true`, and `timezone` was `null` (Prefect's default). |
| Filter started flow runs | `200` | `200` | `state_name` was `Completed` and `start_time` was `2026-12-08T08:40:04.884724Z`. |
| Read nonexistent deployment | `404` | `404` | The JSON error was `{"detail":"Deployment not found"}`. |

The screenshots show the request, HTTP status, and selected fields from each
response. The authorization token is masked.

**Deployment lookup**

![Prefect Cloud deployment lookup returned HTTP 200](output/prefect_api/screenshots/deployment.png)

**Flow lookup**

![Prefect Cloud flow lookup returned HTTP 200](output/prefect_api/screenshots/flow.png)

**Deployment schedules**

![Prefect Cloud schedule lookup returned HTTP 200](output/prefect_api/screenshots/schedule.png)

**Latest started flow run**

![Prefect Cloud run filter and response with HTTP 200](output/prefect_api/screenshots/flow_run.png)

**Missing deployment**

![Prefect Cloud missing deployment returned HTTP 404](output/prefect_api/screenshots/missing_deployment.png)

**Application details**

![Application details displayed from live Prefect Cloud API responses](output/prefect_api/screenshots/application_details.png)

The project test suite passed all 17 tests. On the verification machine, pytest
was run with `-p no:debugging` to work around a local Python `readline` crash.
