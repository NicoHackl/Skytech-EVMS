"""Supervisor- und Home-Assistant-Zugriff des EVMS.

Liest eigene Add-on-Angaben (Sidebar-Fuß), installierte Add-ons (Data Insight finden) und
HA-Zustände (Schnittstellen von HEMS und Provider, HEMS-Helfer, Fahrzeugplatz-Helfer). Schreibt
genau eine Entität: `sensor.evms_schnittstelle` (P5b). Token und Antworten erscheinen nie im Log.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import aiohttp

log = logging.getLogger(__name__)

_SUPERVISOR_URL = os.environ.get("SUPERVISOR_URL", "http://supervisor")
_TIMEOUT = aiohttp.ClientTimeout(total=10)


class HaUnavailable(RuntimeError):
    """Home Assistant nicht erreichbar; der Zyklus fällt aus."""


class SupervisorClient:
    def __init__(self, token: str | None = None, base_url: str | None = None) -> None:
        self._token = os.environ.get("SUPERVISOR_TOKEN", "") if token is None else token
        self._base = (base_url or _SUPERVISOR_URL).rstrip("/")
        self._session: aiohttp.ClientSession | None = None

    @property
    def available(self) -> bool:
        return bool(self._token)

    async def _get(self, path: str) -> Any:
        if not self.available:
            return None
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(headers={"Authorization": f"Bearer {self._token}"})
        try:
            async with self._session.get(f"{self._base}{path}", timeout=_TIMEOUT) as response:
                if response.status >= 400:
                    log.warning("Supervisor GET %s: HTTP %s", path, response.status)
                    return None
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            log.warning("Supervisor GET %s fehlgeschlagen: %s", path, type(exc).__name__)
            return None

    async def addon_link(self) -> dict[str, Any]:
        """Name und HA-Konfigurationsseite für den Sidebar-Fuß; ohne Supervisor ohne Link."""
        body = await self._get("/addons/self/info")
        data = (body or {}).get("data") or {}
        slug = data.get("slug")
        return {"name": data.get("name") or "Skytech EVMS",
                "config_path": f"/config/app/{slug}/config" if slug else None}

    async def insight_host(self) -> str:
        """Hostname des installierten Add-ons Skytech Data Insight (`_` wird `-`)."""
        body = await self._get("/addons")
        for addon in ((body or {}).get("data") or {}).get("addons") or []:
            slug = str(addon.get("slug") or "")
            if slug == "skytech_data_insight" or slug.endswith("_skytech_data_insight"):
                return slug.replace("_", "-")
        return ""

    async def hems_interface(self) -> dict[str, Any] | None:
        """Attribute von sensor.hems_schnittstelle über die HA-Core-API des Supervisors."""
        body = await self._get("/core/api/states/sensor.hems_schnittstelle")
        return (body or {}).get("attributes") if isinstance(body, dict) else None

    async def state(self, entity_id: str) -> tuple[str, dict[str, Any]] | None:
        """State und Attribute einer Entität; None, wenn sie fehlt oder HA nicht antwortet."""
        if not self.available:
            return None
        session = self._open()
        try:
            async with session.get(f"{self._base}/core/api/states/{entity_id}", timeout=_TIMEOUT) as response:
                if response.status == 404:
                    return None
                if response.status >= 400:
                    raise HaUnavailable(f"HTTP {response.status}")
                body = await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise HaUnavailable(type(exc).__name__) from None
        if not isinstance(body, dict):
            return None
        attributes = body.get("attributes")
        return str(body.get("state")), attributes if isinstance(attributes, dict) else {}

    async def set_state(self, entity_id: str, state: str, attributes: dict[str, Any]) -> None:
        if not self.available:
            raise HaUnavailable("kein Supervisor-Zugang")
        session = self._open()
        try:
            async with session.post(f"{self._base}/core/api/states/{entity_id}", timeout=_TIMEOUT,
                                    json={"state": state, "attributes": attributes}) as response:
                if response.status >= 400:
                    raise HaUnavailable(f"HTTP {response.status}")
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise HaUnavailable(type(exc).__name__) from None

    def _open(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(headers={"Authorization": f"Bearer {self._token}"})
        return self._session

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()


def evms_charge_points(attributes: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Ladepunkte des HEMS mit Anbindung `evms` aus `ladeziele` (Watt-Ladeprotokoll 1)."""
    targets = (attributes or {}).get("ladeziele") or {}
    if not isinstance(targets, dict):
        return []
    result = []
    for prefix, values in sorted(targets.items()):
        if isinstance(values, dict) and values.get("anbindung") == "evms":
            result.append({"prefix": prefix, "ladeplan": values.get("ladeplan"), "profil": values.get("profil"),
                           "zugang": values.get("zugang"), "leistung_w": values.get("leistung_w"),
                           "grund": values.get("grund")})
    return result
