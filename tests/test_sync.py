"""Abgleich mit Data Insight über eine Attrappe des Clients."""

import asyncio

from insight_client import InsightError, InsightRejected
from store import Store
from sync import InsightSync


class FakeClient:
    def __init__(self, settings, fail_on=None, reject=None, connect_error=None):
        self.settings = settings
        self.sent = []
        self.calls = 0
        self.fail_on = fail_on
        self.reject = reject or set()
        self.connect_error = connect_error

    async def connect(self):
        if self.connect_error:
            raise InsightError(self.connect_error)

    async def send(self, entry):
        self.calls += 1
        if self.fail_on is not None and self.calls == self.fail_on + 1:
            raise InsightError("Verbindung zu Data Insight unterbrochen")
        if entry["id"] in self.reject:
            raise InsightRejected("Data Insight lehnt ab: Fahrzeug x ist unbekannt.")
        self.sent.append(entry)
        return "neu"

    async def close(self):
        pass


def _sync(store, **client_kwargs):
    clients = []

    async def host():
        return "data-insight"

    def factory(settings):
        clients.append(FakeClient(settings, **client_kwargs))
        return clients[-1]

    return InsightSync(store, "geheim", 5432, host, client_factory=factory), clients


def test_ohne_passwort_nur_hinweis(tmp_path):
    async def host():
        return "x"
    status = asyncio.run(InsightSync(Store(tmp_path), "", 5432, host).tick())
    assert status["konfiguriert"] is False and "Passwort" in status["grund"]


def test_uebertraegt_in_reihenfolge_und_leert_postausgang(tmp_path):
    store = Store(tmp_path)
    vw = store.save_vehicle(None, {"name": "VW"})["fahrzeug_id"]
    store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": vw})
    sync, clients = _sync(store)
    status = asyncio.run(sync.tick())
    assert status["verbunden"] and status["grund"] is None
    assert [e["art"] for e in clients[0].sent] == ["fahrzeug", "platz"]
    assert clients[0].settings.host == "data-insight" and store.outbox() == []


def test_abbruch_behaelt_rest_und_ablehnung_wird_verworfen(tmp_path):
    store = Store(tmp_path)
    a = store.save_vehicle(None, {"name": "A"})["fahrzeug_id"]
    store.save_vehicle(None, {"name": "B"})
    store.save_vehicle(None, {"name": "C"})
    sync, clients = _sync(store, fail_on=1, reject={a})
    status = asyncio.run(sync.tick())
    # A abgelehnt und verworfen, B unterbrochen: B und C bleiben liegen.
    assert status["verbunden"] is False and "unterbrochen" in status["grund"]
    assert [v["art"] for v in status["verworfen"]] == ["fahrzeug"]
    assert [e["daten"]["name"] for e in store.outbox()] == ["B", "C"]


def test_verbindungsfehler_laesst_alles_liegen(tmp_path):
    store = Store(tmp_path)
    store.save_vehicle(None, {"name": "VW"})
    sync, _ = _sync(store, connect_error="Data Insight nicht erreichbar")
    status = asyncio.run(sync.tick())
    assert status["verbunden"] is False and status["grund"] == "Data Insight nicht erreichbar"
    assert len(store.outbox()) == 1
