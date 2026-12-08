"""Zyklus der Ladevermittlung: HA-Zustände lesen, `ChargingEngine` rechnen lassen, veröffentlichen.

Gelesen wird alle `READ_INTERVAL_S` Sekunden je Entität über die HA-Core-API des Supervisors.
`sensor.evms_schnittstelle` wird geschrieben, sobald sich etwas ändert, spätestens alle
`CYCLE_INTERVAL_S` Sekunden; `evms_zyklus_zaehler` zählt jede Veröffentlichung (EVMS-Lebenszeichen,
Vertrag EVMS–Provider 0.6). Antwortet Home Assistant nicht, fällt der Zyklus aus und der Zähler
bleibt stehen: Provider und HEMS stoppen dann nach ihrer Frist selbst.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from charging import CYCLE_INTERVAL_S, INTERFACE_ENTITY, ChargingEngine
from supervisor_client import HaUnavailable, SupervisorClient

log = logging.getLogger(__name__)

READ_INTERVAL_S = 2.0


class HaLink:
    def __init__(self, engine: ChargingEngine, supervisor: SupervisorClient) -> None:
        self.engine = engine
        self.supervisor = supervisor
        self.counter = 0
        self.reachable: bool | None = None
        self._published: tuple[str, dict[str, Any]] | None = None
        self._published_at = 0.0

    async def run(self) -> None:
        if not self.supervisor.available:
            log.warning("Kein Supervisor-Zugang: Ladevermittlung ruht.")
            return
        while True:
            await self.tick()
            await asyncio.sleep(READ_INTERVAL_S)

    async def tick(self) -> None:
        """Ein Zyklus. Wirft nie."""
        try:
            ids = list(dict.fromkeys(self.engine.needed_entities()))
            values = await asyncio.gather(*(self.supervisor.state(entity) for entity in ids))
            state, attributes = self.engine.step(dict(zip(ids, values)))
            now = time.monotonic()
            if (state, attributes) != self._published or now - self._published_at >= CYCLE_INTERVAL_S:
                self.counter += 1
                await self.supervisor.set_state(INTERFACE_ENTITY, state, {
                    **attributes, "evms_zyklus_zaehler": self.counter, "evms_zyklus_intervall_s": CYCLE_INTERVAL_S,
                    "friendly_name": "EVMS Schnittstelle", "icon": "mdi:ev-station"})
                self._published, self._published_at = (state, attributes), now
            if self.reachable is False:
                log.info("Home Assistant wieder erreichbar – Ladevermittlung läuft.")
            self.reachable = True
        except HaUnavailable as exc:
            if self.reachable is not False:
                log.warning("Home Assistant nicht erreichbar (%s) – Ladevermittlung pausiert.", exc)
            self.reachable = False
        except Exception:  # noqa: BLE001 – der Zyklus darf den Dienst nie beenden
            log.exception("Fehler im Zyklus der Ladevermittlung")
