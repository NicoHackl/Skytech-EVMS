"""Abgleich des Postausgangs mit Data Insight (Vertrag contract_evms_data_insight 0.8).

Überträgt in Reihenfolge und entfernt jeden bestätigten Eintrag. Ein abgelehnter Eintrag
(Eingabefehler) blockiert nicht den Rest: er wird mit Grund verworfen und im Status gezeigt.
Bei Verbindungsfehlern bleibt alles liegen und wird im nächsten Takt wiederholt. EVMS läuft
ohne Data Insight weiter.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from insight_client import InsightClient, InsightError, InsightRejected, InsightSettings
from store import Store

log = logging.getLogger(__name__)


@dataclass
class SyncStatus:
    konfiguriert: bool = False
    verbunden: bool = False
    grund: str | None = None
    letzter_abgleich: str | None = None
    verworfen: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"konfiguriert": self.konfiguriert, "verbunden": self.verbunden, "grund": self.grund,
                "letzter_abgleich": self.letzter_abgleich, "verworfen": self.verworfen[-20:]}


class InsightSync:
    def __init__(self, store: Store, password: str, port: int, resolve_host: Callable[[], Awaitable[str]],
                 client_factory: Callable[[InsightSettings], Any] = InsightClient) -> None:
        self.store = store
        self._password = password
        self._port = port
        self._resolve_host = resolve_host
        self._client_factory = client_factory
        self.client: Any = None
        self.status = SyncStatus(konfiguriert=bool(password))
        if not password:
            self.status.grund = "Kein Passwort für Data Insight eingetragen"

    async def tick(self) -> dict[str, Any]:
        """Ein Abgleich. Wirft nie."""
        removed = self.store.compact_outbox()
        if removed:
            log.warning("Postausgang älter als 30 Tage: %d Zwischenstände verdichtet.", removed)
        if not self.status.konfiguriert:
            return self.status.as_dict()
        try:
            if self.client is None:
                host = await self._resolve_host()
                if not host:
                    raise InsightError("Add-on Skytech Data Insight nicht gefunden")
                self.client = self._client_factory(InsightSettings(host, self._port, self._password))
            await self.client.connect()
            self.status.verbunden, self.status.grund = True, None
            await self._push()
            self.status.letzter_abgleich = datetime.now(timezone.utc).isoformat()
        except InsightError as exc:
            self.status.verbunden, self.status.grund = False, str(exc)
            log.warning("Data Insight: %s", exc)
        return self.status.as_dict()

    async def _push(self) -> None:
        confirmed = 0
        try:
            for entry in self.store.outbox():
                try:
                    await self.client.send(entry)
                except InsightRejected as exc:
                    # Fachlich abgelehnt: Wiederholen hilft nicht. Sichtbar verwerfen.
                    self.status.verworfen.append({"art": entry["art"], "id": entry["id"],
                                                  "grund": str(exc), "erstellt": entry["erstellt"]})
                    log.error("Data Insight lehnt %s %s ab: %s", entry["art"], entry["id"], exc)
                confirmed += 1
        finally:
            self.store.confirm(confirmed)

    async def month_summary(self, first_day: Any, next_month: Any) -> dict[str, Any]:
        """Monatsauswertung aus Data Insight; wirft InsightError, wenn es nicht erreichbar ist."""
        if not self.status.konfiguriert:
            raise InsightError(self.status.grund or "Data Insight nicht eingerichtet")
        if self.client is None:
            host = await self._resolve_host()
            if not host:
                raise InsightError("Add-on Skytech Data Insight nicht gefunden")
            self.client = self._client_factory(InsightSettings(host, self._port, self._password))
        await self.client.connect()
        return await self.client.month_summary(first_day, next_month)

    async def close(self) -> None:
        if self.client is not None:
            await self.client.close()
