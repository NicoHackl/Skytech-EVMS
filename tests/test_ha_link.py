"""Zyklus gegen ein simuliertes Home Assistant: lesen, veröffentlichen, Lebenszeichen."""

import asyncio

from charging import INTERFACE_ENTITY, ChargingEngine
from ha_link import HaLink
from store import Store
from supervisor_client import HaUnavailable


class FakeHa:
    available = True

    def __init__(self) -> None:
        self.states: dict = {}
        self.published: list = []
        self.down = False

    async def state(self, entity_id):
        if self.down:
            raise HaUnavailable("ClientConnectorError")
        return self.states.get(entity_id)

    async def set_state(self, entity_id, state, attributes):
        self.published.append((entity_id, state, attributes))


def test_veroeffentlicht_bei_aenderung_und_zaehlt(tmp_path):
    store = Store(tmp_path)
    store.save_link("wallbox", {"anschluss": "goe_garage"})
    ha = FakeHa()
    link = HaLink(ChargingEngine(store), ha)

    async def run():
        await link.tick()
        await link.tick()  # nichts geändert, Frist nicht um: keine Veröffentlichung
        assert len(ha.published) == 1
        entity, state, attrs = ha.published[0]
        assert entity == INTERFACE_ENTITY and state == "wallbox"
        assert attrs["evms_zyklus_zaehler"] == 1 and attrs["evms_zyklus_intervall_s"] == 10
        assert attrs["wallbox_freigabe"] is False and attrs["anschluesse"] == {}
        ha.states["sensor.wallbox_provider_schnittstelle"] = ("evms", {
            "ladevertrag_version": 1, "instanz_id": "p", "goe_garage_zuordnung_id": "pz",
            "goe_garage_rueckmeldung_zaehler": 1, "goe_garage_verbunden": False, "goe_garage_befehlsweg": "evms"})
        await link.tick()
        assert ha.published[-1][2]["evms_zyklus_zaehler"] == 2
        assert ha.published[-1][2]["anschluesse"]["goe_garage"]["leistung_w"] == 0
        ha.down = True
        await link.tick()
        assert link.reachable is False and len(ha.published) == 2

    asyncio.run(run())
