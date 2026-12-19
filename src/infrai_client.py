"""Small typed-enough REST client for the two scheduler reads and writes used here."""
from __future__ import annotations

import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: object, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = json.dumps(payload).encode() if payload is not None else None
        request = Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(4):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = None
            except HTTPError as error:
                status = error.code
                raw = error.read()
                retry_after = error.headers.get("Retry-After")
            except URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error.reason), 0) from error

            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "request rejected"}
                code = str(detail.get("code", "REQUEST_REJECTED")) if isinstance(detail, dict) else "REQUEST_REJECTED"
                if status < 500:
                    raise InfraiError(code, detail, status)
                if attempt == 3:
                    raise InfraiError(code, detail, status)
            elif status < 500:
                return envelope.get("data") or {}
            elif attempt == 3:
                raise InfraiError("SERVER_ERROR", envelope.get("error"), status)

            if status == 429 or status >= 500:
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                time.sleep(delay)
        raise InfraiError("REQUEST_REJECTED", "retry budget exhausted", status)

    def cron_create(self, cron_expr: str, task: str) -> dict[str, Any]:
        return self._request("POST", "/v1/cron/create", {"cron_expr": cron_expr, "task": task})

    def cron_runs_list(self, job_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/cron/runs/list/{job_id}")


class CronNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self._client = client
        self.runs = RunsNamespace(client)

    def create(self, cron_expr: str, task: str) -> dict[str, Any]:
        return self._client.cron_create(cron_expr, task)

class RunsNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self._client = client

    def list(self, job_id: str) -> dict[str, Any]:
        return self._client.cron_runs_list(job_id)


class InfraiNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self.cron = CronNamespace(client)


def infrai_from_environment() -> InfraiNamespace:
    return InfraiNamespace(InfraiClient())
