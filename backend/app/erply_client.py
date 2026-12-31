"""READONLY Erply API client.

Authenticates with username/password, caches the session key, and exposes
helper methods for the warehouse receiving flow.
"""
from typing import Any

import httpx
from fastapi import HTTPException

from app.config import settings


class ErplyClient:
    def __init__(self) -> None:
        self._session_key: str | None = None
        self._client = httpx.Client(timeout=60.0)

    def _authenticate(self) -> str:
        if not settings.erply_username or not settings.erply_password:
            raise HTTPException(status_code=500, detail="Erply credentials not configured")

        resp = self._client.post(
            settings.erply_base_url,
            data={
                "request": "verifyUser",
                "clientCode": settings.erply_client_code,
                "username": settings.erply_username,
                "password": settings.erply_password,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status", {})
        if status.get("responseStatus") != "ok":
            raise HTTPException(
                status_code=502,
                detail=f"Erply authentication failed: {status.get('errorCode')}",
            )
        records = data.get("records", [])
        if not records:
            raise HTTPException(status_code=502, detail="Erply authentication returned no records")
        self._session_key = records[0]["sessionKey"]
        return self._session_key

    @property
    def session_key(self) -> str:
        if self._session_key is None:
            self._authenticate()
        return self._session_key  # type: ignore[return-value]

    def _classic_api_call(
        self, request: str, extra_params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "request": request,
            "clientCode": settings.erply_client_code,
            "sessionKey": self.session_key,
        }
        if extra_params:
            params.update(extra_params)

        resp = self._client.post(settings.erply_base_url, data=params)
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status", {})
        if status.get("responseStatus") != "ok":
            raise HTTPException(
                status_code=502,
                detail=f"Erply {request} failed: {status.get('errorCode')}",
            )
        return data

    def get_products(
        self,
        code: str | None = None,
        code2: str | None = None,
        name: str | None = None,
        records_on_page: int = 1000,
        page_no: int = 1,
    ) -> list[dict[str, Any]]:
        """Fetch products from Erply, optionally filtered.

        If code/code2/name are provided, we call getProducts with search-like
        filters. Erply filters are exact for code/code2; name search is not
        directly supported, so we fall back to filtering client-side.
        """
        params: dict[str, Any] = {"recordsOnPage": records_on_page, "pageNo": page_no}
        if code:
            params["code"] = code
        if code2:
            params["code2"] = code2
        # name is not a getProducts filter; fetch a chunk and filter later
        if name and not code and not code2:
            params["recordsOnPage"] = min(1000, records_on_page)

        data = self._classic_api_call("getProducts", params)
        products = data.get("records", [])

        if name and not code and not code2:
            needle = name.lower()
            products = [p for p in products if needle in (p.get("name") or "").lower()]
        return products

    def get_product_units(self) -> dict[int, str]:
        """Return a map of unitID -> unitName."""
        data = self._classic_api_call("getProductUnits")
        return {
            int(u["id"]): u["name"]
            for u in data.get("records", [])
            if u.get("id") and u.get("name")
        }

    def get_warehouses(self) -> list[dict[str, Any]]:
        data = self._classic_api_call("getWarehouses")
        return data.get("records", [])

    def get_bins(self, code_prefix: str = "", page_size: int = 1000) -> list[dict[str, Any]]:
        """Fetch active bins from the Erply WMS API."""
        url = f"{settings.erply_wms_base_url}v1/bin"
        headers = {
            "clientCode": settings.erply_client_code,
            "sessionKey": self.session_key,
        }
        params: dict[str, Any] = {"pageSize": page_size}
        if code_prefix:
            params["code"] = code_prefix

        resp = self._client.get(url, headers=headers, params=params)
        resp.raise_for_status()
        bins = resp.json()
        if not isinstance(bins, list):
            return []
        return [b for b in bins if b.get("active")]


# Module-level singleton for the application.
erply = ErplyClient()
