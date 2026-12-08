"""Ladevermittlung gegen einen simulierten Provider und ein simuliertes HEMS (P5b)."""

from datetime import datetime, timedelta, timezone

from charging import HEMS_ENTITY, PROVIDER_ENTITY, ChargingEngine
from store import Store

A, P = "goe_garage", "wallbox"
HELPER = f"input_number.ems_{P}_anforderung_leistung_w"


class Clock:
    def __init__(self) -> None:
        self.mono = 1000.0
        self.wall = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)

    def advance(self, seconds: float) -> None:
        self.mono += seconds
        self.wall += timedelta(seconds=seconds)


class Sim:
    """Provider, HEMS und Helfer; jeder `step` ist ein EVMS-Zyklus."""

    def __init__(self, tmp_path, clock: Clock | None = None, store: Store | None = None) -> None:
        self.clock = clock or Clock()
        self.store = store or Store(tmp_path, clock=lambda: self.clock.wall)
        self.store.save_link(P, {"anschluss": A})
        self.engine = ChargingEngine(self.store, mono=lambda: self.clock.mono, wall=lambda: self.clock.wall)
        self.provider = {"ladevertrag_version": 1, "instanz_id": "prov1", f"{A}_zuordnung_id": "pz1",
                         f"{A}_rueckmeldung_zaehler": 0, f"{A}_freigabe": True, f"{A}_sperrgrund": None,
                         f"{A}_istleistung_w": 0.0, f"{A}_minimum_w": 1380.0, f"{A}_maximum_w": 11040.0,
                         f"{A}_energie_wh": 5000.0, f"{A}_verbunden": False, f"{A}_befehlsweg": "evms",
                         f"{A}_rfid_scan": None}
        self.hems_counter = 0
        self.target = {"anbindung": "evms", "zuordnung_id": "", "leistung_w": 0, "zugang": "frei"}
        self.helpers: dict[str, str] = {HELPER: "0"}
        self.out: dict = {}

    def measure(self, **fields) -> None:
        self.provider.update({f"{A}_{key}": value for key, value in fields.items()})
        self.provider[f"{A}_rueckmeldung_zaehler"] += 1

    def scan(self, scan_id: str, code: str) -> None:
        self.measure(rfid_scan={"scan_id": scan_id, "kennung": code, "gelesen_um": None, "quelle": "modbus"})

    def step(self, hems_cycle: bool = True) -> dict:
        if hems_cycle:
            self.hems_counter += 1
        states = {PROVIDER_ENTITY: ("evms", self.provider),
                  HEMS_ENTITY: ("", {"zyklus_zaehler": self.hems_counter, "zyklus_intervall_s": 30,
                                     "ladeziele": {P: self.target}})}
        states.update({entity: (value, {}) for entity, value in self.helpers.items()})
        _, self.out = self.engine.step(states)
        return self.out

    def budget(self, watt: float) -> dict:
        """HEMS schreibt den Helfer und bestätigt Weg und die gemeldete EVMS-Zuordnung."""
        self.helpers[HELPER] = str(watt)
        self.target.update(zuordnung_id=self.out[f"{P}_zuordnung_id"], leistung_w=watt)
        return self.step()

    @property
    def sent(self) -> float:
        return self.out["anschluesse"][A]["leistung_w"]


def _vehicle(store: Store, name="VW ID7", code="AA11", place="fahrzeug1") -> str:
    vehicle = store.save_vehicle(None, {"name": name})["fahrzeug_id"]
    store.save_feature(None, {"art": "rfid", "name": f"Chip {name}", "fahrzeug_id": vehicle, "kennung": code})
    if place:
        store.assign_place({"platz": place, "fahrzeug_id": vehicle})
    return vehicle


def _place_helpers(sim: Sim, place="fahrzeug1", freigabe="on", maximum="7400") -> None:
    sim.helpers.update({f"input_select.evms_{place}_ladeplan": "Schnell", f"input_number.evms_{place}_prioritat": "2",
                        f"input_number.evms_{place}_min_technisch_w": "2300",
                        f"input_number.evms_{place}_max_technisch_w": maximum,
                        f"input_boolean.evms_{place}_freigabe": freigabe})


def _vorgaenge(store: Store) -> list[dict]:
    return [entry for entry in store.outbox() if entry["art"] == "vorgang"]


def test_gast_im_freien_modus_bekommt_das_hems_budget(tmp_path):
    sim = Sim(tmp_path)
    sim.step()
    assert sim.out[f"{P}_freigabe"] is False and sim.out[f"{P}_sperrgrund"] == "Kein Fahrzeug angesteckt"
    sim.measure(verbunden=True)
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "gast" and out[f"{P}_freigabe"] is True
    assert out[f"{P}_minimum_w"] == 1380 and out[f"{P}_maximum_w"] == 11040
    assert out["anschluesse"][A] == {"zuordnung_id": "pz1", "leistung_w": 0.0, "hems_prefix": P}
    sim.budget(4140.7)
    assert sim.sent == 4140  # abgerundet
    sim.budget(20000)
    assert sim.sent == 11040  # EVMS kürzt auf das wirksame Maximum
    vorgang = _vorgaenge(sim.store)
    assert len(vorgang) == 1 and vorgang[0]["daten"]["zulassung"] == "gast" and vorgang[0]["daten"]["ende"] is None


def test_budget_nur_mit_lebenszeichen_weg_und_zuordnung(tmp_path):
    sim = Sim(tmp_path)
    sim.step()
    sim.measure(verbunden=True)
    sim.step()
    sim.budget(5000)
    assert sim.sent == 5000
    sim.target["zuordnung_id"] = "alt"
    sim.step()
    assert sim.sent == 0
    sim.budget(5000)
    sim.target["leistung_w"] = 0  # Null im Commit gilt sofort
    sim.step()
    assert sim.sent == 0
    sim.budget(5000)
    sim.target["anbindung"] = "wallbox_provider"
    sim.step()
    assert sim.sent == 0
    sim.target["anbindung"] = "evms"
    sim.budget(5000)
    sim.clock.advance(91)
    sim.step(hems_cycle=False)  # HEMS steht
    assert sim.sent == 0


def test_rueckmeldezaehler_folgt_nur_dem_provider(tmp_path):
    sim = Sim(tmp_path)
    first = sim.step()[f"{P}_rueckmeldung_zaehler"]
    assert sim.step()[f"{P}_rueckmeldung_zaehler"] == first
    sim.measure(istleistung_w=0.0)
    assert sim.step()[f"{P}_rueckmeldung_zaehler"] == first + 1


def test_nur_bekannte_fahrzeuge_mit_rfid_und_fahrzeugplatz(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store)
    _place_helpers(sim)
    sim.target["zugang"] = "nur_bekannte"
    sim.step()
    sim.measure(verbunden=True)
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "keine" and out[f"{P}_freigabe"] is False
    assert not _vorgaenge(sim.store)
    before = out[f"{P}_zuordnung_id"]
    sim.scan("s1", "AA11")
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "fahrzeug" and out[f"{P}_fahrzeug_name"] == "VW ID7"
    assert out[f"{P}_fahrzeugplatz"] == "fahrzeug1" and out[f"{P}_zuordnung_id"] != before
    assert out[f"{P}_fahrzeug_ladeplan"] == "schnell" and out[f"{P}_fahrzeug_prioritat"] == 2
    assert out[f"{P}_minimum_w"] == 2300 and out[f"{P}_maximum_w"] == 7400
    assert out[f"{P}_freigabe"] is True
    assert "AA11" not in repr(out)  # Kennung nie in der Schnittstelle
    sim.budget(9000)
    assert sim.sent == 7400
    data = _vorgaenge(sim.store)[-1]["daten"]
    assert data["zulassung"] == "fahrzeug" and data["fahrzeug_id"] == vehicle and data["erkannt_ab"] is None

    sim.helpers["input_boolean.evms_fahrzeug1_freigabe"] = "off"
    out = sim.step()
    assert out[f"{P}_freigabe"] is False and out[f"{P}_sperrgrund"] == "Fahrzeug nicht freigegeben"
    assert sim.sent == 0


def test_scanfenster_vor_dem_anstecken(tmp_path):
    sim = Sim(tmp_path)
    _vehicle(sim.store)
    _place_helpers(sim)
    sim.target["zugang"] = "nur_bekannte"
    sim.scan("alt", "AA11")
    sim.step()
    sim.clock.advance(200)  # älter als 120 s
    sim.measure(verbunden=True)
    assert sim.step()[f"{P}_zuordnung_art"] == "keine"
    sim.measure(verbunden=False)
    sim.step()
    sim.scan("neu", "AA11")
    sim.step()
    sim.clock.advance(60)
    sim.measure(verbunden=True)
    assert sim.step()[f"{P}_zuordnung_art"] == "fahrzeug"


def test_spaete_erkennung_eines_gasts_und_abstecken(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store)
    _place_helpers(sim)
    sim.step()
    sim.measure(verbunden=True)
    guest = sim.step()
    assert guest[f"{P}_zuordnung_art"] == "gast"
    sim.clock.advance(600)
    sim.scan("s1", "AA11")
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "fahrzeug" and out[f"{P}_zuordnung_id"] != guest[f"{P}_zuordnung_id"]
    data = _vorgaenge(sim.store)[-1]["daten"]
    assert data["zulassung"] == "gast" and data["fahrzeug_id"] == vehicle and data["erkannt_ab"]

    sim.measure(verbunden=False)
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "keine" and sim.store.running(A) is None
    last = _vorgaenge(sim.store)[-1]
    assert last["daten"]["ende"] and last["revision"] == 3


def test_zweite_karte_ergibt_nur_einen_hinweis(tmp_path):
    sim = Sim(tmp_path)
    first = _vehicle(sim.store)
    _vehicle(sim.store, name="Audi", code="BB22", place="fahrzeug2")
    _place_helpers(sim)
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    sim.step()
    sim.scan("s2", "BB22")
    out = sim.step()
    assert out[f"{P}_fahrzeug_name"] == "VW ID7"
    assert sim.store.running(A)["fahrzeug_id"] == first
    assert "Audi" in sim.engine.link_status()[0]["hinweis"]


def test_unbekannte_karte_wird_ignoriert(tmp_path):
    sim = Sim(tmp_path)
    sim.measure(verbunden=True)
    sim.step()
    sim.scan("s1", "0042")
    out = sim.step()
    session = sim.store.running(A)
    assert sim.store.feature_by_code("0042") is None and sim.store.features() == []
    assert session["merkmal_id"] is None and out[f"{P}_zuordnung_art"] == "gast"


def test_ersatzwerte_des_platzes_aber_nie_fuer_die_freigabe(tmp_path):
    sim = Sim(tmp_path)
    _vehicle(sim.store)
    sim.store.save_place_fallback("fahrzeug1", {"ladeplan": "ueberschuss", "prioritat": 4,
                                                "min_technisch_w": 1400, "max_technisch_w": 3700})
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    out = sim.step()
    assert out[f"{P}_fahrzeug_ladeplan"] == "ueberschuss" and out[f"{P}_fahrzeug_prioritat"] == 4
    assert out[f"{P}_maximum_w"] == 3700
    assert out[f"{P}_freigabe"] is False and out[f"{P}_sperrgrund"] == "Fahrzeugfreigabe fehlt"
    sim.helpers["input_boolean.evms_fahrzeug1_freigabe"] = "on"
    assert sim.step()[f"{P}_freigabe"] is True


def test_fahrzeug_ohne_platz_laedt_wie_gast(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store, place=None)
    sim.target["zugang"] = "nur_bekannte"
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    out = sim.step()
    assert out[f"{P}_zuordnung_art"] == "gast" and out[f"{P}_freigabe"] is True
    assert out[f"{P}_fahrzeug_name"] is None and out[f"{P}_maximum_w"] == 11040
    assert sim.engine.link_status()[0]["fahrzeug_name"] == "VW ID7"
    data = _vorgaenge(sim.store)[-1]["daten"]
    assert data["zulassung"] == "fahrzeug" and data["fahrzeug_id"] == vehicle
    sim.measure(befehlsweg="hems_watt")
    assert "Skytech EVMS" in sim.step()[f"{P}_sperrgrund"]


def test_fahrzeugkennung_hat_vorrang_vor_rfid(tmp_path):
    sim = Sim(tmp_path)
    _vehicle(sim.store)
    audi = _vehicle(sim.store, name="Audi", code="BB22", place="fahrzeug2")
    sim.store.save_feature(None, {"art": "fahrzeugkennung", "name": "Audi-ID", "fahrzeug_id": audi,
                                  "kennung": "VIN-AUDI"})
    _place_helpers(sim, place="fahrzeug2")
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    assert sim.step()[f"{P}_fahrzeug_name"] == "VW ID7"
    sim.measure(fahrzeugkennung="VIN-AUDI")
    out = sim.step()
    assert out[f"{P}_fahrzeug_name"] == "Audi" and sim.store.running(A)["erkannt_durch"] == "fahrzeugkennung"
    sim.scan("s2", "AA11")
    assert sim.step()[f"{P}_fahrzeug_name"] == "Audi"  # Karte ändert eine Kennung-Zuordnung nicht
    sim.measure(fahrzeugkennung="UNBEKANNT")
    assert sim.step()[f"{P}_fahrzeug_name"] == "Audi"


def test_dieselbe_karte_an_zwei_ladepunkten(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store)
    sim.store.running_all()
    sim.store.start_session("goe_carport", "carport", "cz1")
    sim.store.update_session("goe_carport", fahrzeug_id=vehicle, zulassung="fahrzeug")
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    out = sim.step()
    assert sim.store.running(A)["fahrzeug_id"] is None and out[f"{P}_zuordnung_art"] == "gast"
    assert "carport" in sim.engine.link_status()[0]["hinweis"]


def test_wiederanlauf_setzt_den_vorgang_fort(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store)
    _place_helpers(sim)
    sim.scan("s1", "AA11")
    sim.measure(verbunden=True)
    before = sim.step()
    session = sim.store.running(A)

    restarted = Sim(tmp_path, clock=sim.clock, store=Store(tmp_path, clock=lambda: sim.clock.wall))
    restarted.provider = sim.provider
    restarted.helpers = sim.helpers
    out = restarted.step()
    assert restarted.store.running(A)["vorgang_id"] == session["vorgang_id"]
    assert out[f"{P}_zuordnung_art"] == "fahrzeug" and restarted.store.running(A)["fahrzeug_id"] == vehicle
    assert out[f"{P}_zuordnung_id"] != before[f"{P}_zuordnung_id"]  # Budget beginnt neu
    assert restarted.engine.instance_id != sim.engine.instance_id


def test_wiederanlauf_mit_neuer_provider_zuordnung_beendet_den_vorgang(tmp_path):
    sim = Sim(tmp_path)
    sim.measure(verbunden=True)
    sim.step()
    old = sim.store.running(A)
    sim.clock.advance(3600)

    restarted = Sim(tmp_path, clock=sim.clock, store=Store(tmp_path, clock=lambda: sim.clock.wall))
    restarted.provider = {**sim.provider, f"{A}_zuordnung_id": "pz2"}
    restarted.step()
    assert restarted.store.running(A)["vorgang_id"] != old["vorgang_id"]
    ended = [e for e in _vorgaenge(restarted.store) if e["id"] == old["vorgang_id"]][-1]
    assert ended["daten"]["ende"] == old["zuletzt_gesehen"]


def test_neue_provider_zuordnung_ist_ein_neues_anstecken(tmp_path):
    sim = Sim(tmp_path)
    sim.measure(verbunden=True)
    sim.step()
    first = sim.store.running(A)["vorgang_id"]
    sim.measure(zuordnung_id="pz2")
    sim.step()
    assert sim.store.running(A)["vorgang_id"] != first
    assert sim.out["anschluesse"][A]["zuordnung_id"] == "pz2"


def test_korrektur_ordnet_vorgang_um(tmp_path):
    sim = Sim(tmp_path)
    vehicle = _vehicle(sim.store)
    sim.measure(verbunden=True)
    sim.step()
    sim.measure(verbunden=False)
    sim.step()
    session = sim.store.sessions()[0]
    corrected = sim.store.correct_session(session["vorgang_id"], {"fahrzeug_id": vehicle,
                                                                  "korrektur_grund": "Gast war der VW"})
    assert corrected["fahrzeug_id"] == vehicle and corrected["revision"] == session["revision"] + 1
    data = _vorgaenge(sim.store)[-1]["daten"]
    assert data["korrigiert_von"] == "betreiber" and data["zulassung"] == "gast"
