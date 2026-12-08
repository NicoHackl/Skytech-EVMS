"""Lokale Ablage: Prüfung, Revisionen, Postausgang und Verdichtung nach 30 Tagen."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from store import NotFound, Store, StoreError

T0 = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self):
        self.now = T0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(tmp_path, clock):
    return Store(tmp_path, clock=clock)


def test_fahrzeug_anlegen_aendern_revision_und_postausgang(store, tmp_path):
    vw = store.save_vehicle(None, {"name": "VW ID7", "kapazitaet_kwh": 77, "kennzeichen": "PA-N 1"})
    assert vw["revision"] == 1 and vw["fahrzeug_id"].startswith("f_")
    assert store.save_vehicle(vw["fahrzeug_id"], {"name": "VW ID7", "kapazitaet_kwh": 77,
                                                  "kennzeichen": "PA-N 1"})["revision"] == 1
    changed = store.save_vehicle(vw["fahrzeug_id"], {"name": "VW ID7 Nico", "kapazitaet_kwh": 77})
    assert changed["revision"] == 2 and changed["kennzeichen"] is None
    outbox = store.outbox()
    assert [(e["art"], e["revision"]) for e in outbox] == [("fahrzeug", 1), ("fahrzeug", 2)]
    assert outbox[1]["daten"]["name"] == "VW ID7 Nico"
    # Persistiert und nach einem Neustart wieder da.
    assert Store(tmp_path).vehicles()[0]["name"] == "VW ID7 Nico"


@pytest.mark.parametrize("body,field", [
    ({}, "name"), ({"name": " "}, "name"), ({"name": "x", "kapazitaet_kwh": -1}, "kapazitaet_kwh"),
    ({"name": "x", "kapazitaet_kwh": True}, "kapazitaet_kwh"), ({"name": "x" * 200}, "name"),
    ({"name": "x", "archiviert": "ja"}, "archiviert"),
])
def test_fahrzeug_ungueltig(store, body, field):
    with pytest.raises(StoreError) as caught:
        store.save_vehicle(None, body)
    assert field in caught.value.field_errors


def test_unbekanntes_fahrzeug(store):
    with pytest.raises(NotFound):
        store.save_vehicle("f_gibtsnicht", {"name": "x"})


def test_merkmal_ohne_rohe_kennung_nach_aussen(store, tmp_path):
    vw = store.save_vehicle(None, {"name": "VW"})
    chip = store.save_feature(None, {"art": "rfid", "name": "Chip Nico", "fahrzeug_id": vw["fahrzeug_id"],
                                     "kennung": "04A1B2C3"})
    assert chip["kennung_hinterlegt"] is True and "kennung" not in chip
    assert "04A1B2C3" not in json.dumps(store.outbox())
    assert "04A1B2C3" not in json.dumps(store.features())
    # Lokal bleibt die Kennung für die spätere Erkennung erhalten.
    assert "04A1B2C3" in (tmp_path / "evms.json").read_text()
    with pytest.raises(StoreError) as caught:
        store.save_feature(None, {"art": "funk", "name": "x", "fahrzeug_id": "f_x"})
    assert set(caught.value.field_errors) == {"art", "fahrzeug_id"}


def test_merkmal_neuer_fahrzeugbezug_setzt_gueltig_ab(store, clock):
    a = store.save_vehicle(None, {"name": "A"})
    chip = store.save_feature(None, {"art": "rfid", "name": "Chip"})
    assert chip["fahrzeug_id"] is None and chip["gueltig_ab"] == T0.isoformat()
    clock.now = T0 + timedelta(days=1)
    moved = store.save_feature(chip["merkmal_id"], {"art": "rfid", "name": "Chip", "fahrzeug_id": a["fahrzeug_id"]})
    assert moved["gueltig_ab"] == clock.now.isoformat() and moved["revision"] == 2
    renamed = store.save_feature(chip["merkmal_id"], {"art": "rfid", "name": "Chip 1",
                                                      "fahrzeug_id": a["fahrzeug_id"]})
    assert renamed["gueltig_ab"] == clock.now.isoformat() and renamed["revision"] == 3


def test_platz_eins_zu_eins_und_verlauf(store, clock):
    vw = store.save_vehicle(None, {"name": "VW"})["fahrzeug_id"]
    audi = store.save_vehicle(None, {"name": "Audi"})["fahrzeug_id"]
    store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": vw})
    with pytest.raises(StoreError) as caught:
        store.assign_place({"platz": "fahrzeug2", "fahrzeug_id": vw})
    assert "fahrzeug_id" in caught.value.field_errors
    clock.now = T0 + timedelta(days=30)
    store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": audi})
    place = store.places()[0]
    assert place["fahrzeug_id"] == audi and [e["fahrzeug_id"] for e in place["verlauf"]] == [audi, vw]
    for body, field in (({"platz": "Fahrzeug 1"}, "platz"),
                        ({"platz": "fahrzeug3", "gueltig_ab": "2026-12-07T10:00:00"}, "gueltig_ab")):
        with pytest.raises(StoreError) as caught:
            store.assign_place(body)
        assert field in caught.value.field_errors


def test_postausgang_bestaetigen_warnen_und_verdichten(store, clock):
    vw = store.save_vehicle(None, {"name": "VW"})["fahrzeug_id"]
    for name in ("VW 2", "VW 3"):
        store.save_vehicle(vw, {"name": name})
    store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": vw})
    assert store.outbox_status()["eintraege"] == 4 and not store.outbox_status()["warnung"]
    clock.now = T0 + timedelta(days=26)
    assert store.outbox_status()["warnung"] is True
    assert store.compact_outbox() == 0
    clock.now = T0 + timedelta(days=31)
    assert store.compact_outbox() == 2
    assert [(e["art"], e.get("revision")) for e in store.outbox()] == [("fahrzeug", 3), ("platz", None)]
    store.confirm(1)
    assert [e["art"] for e in store.outbox()] == ["platz"]


def test_unlesbare_datei_sperrt_schreiben(tmp_path):
    (tmp_path / "evms.json").write_text("{kaputt")
    store = Store(tmp_path)
    assert store.file_error and store.vehicles() == []
    with pytest.raises(StoreError):
        store.save_vehicle(None, {"name": "VW"})
    assert (tmp_path / "evms.json").read_text() == "{kaputt"


def test_naechster_freier_platz(tmp_path):
    store = Store(tmp_path)
    assert store.next_free_place() == "fahrzeug1"
    a = store.save_vehicle(None, {"name": "A"})["fahrzeug_id"]
    store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": a})
    assert store.next_free_place() == "fahrzeug2"
    store.assign_place({"platz": "fahrzeug3", "fahrzeug_id": None})
    assert store.next_free_place() == "fahrzeug3"
