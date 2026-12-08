"""Ladevermittlung des EVMS (P5b): HEMS-Ladepunkt ↔ Provider-Anschluss.

Verträge: Watt-Ladeprotokoll 1 (`contract/contract_hems_evms/charging_protocol.md`), HEMS–EVMS 0.15
und EVMS–Provider 0.6. Je verknüpftem Paar (HEMS-Präfix `p`, Anschluss `a`) und Zyklus:

1. **Provider lesen** (`sensor.wallbox_provider_schnittstelle`, Felder `<a>_*`). Ein neuer Wert von
   Prozess, Zuordnung oder Zähler ist eine neue vollständige Rückmeldung; nur dann zählt
   `<p>_rueckmeldung_zaehler` weiter. Steht der Provider, steht auch die Rückmeldung an das HEMS.
2. **Vorgang** (F-04): vom Anstecken bis zum Abstecken. Eine neue Provider-Zuordnung bei gestecktem
   Fahrzeug ist ein neues Anstecken. Der Vorgang liegt in der Ablage und überlebt den Neustart:
   gleiche Provider-Zuordnung und weiter gesteckt ⇒ Fortsetzen mit derselben Fahrzeugzuordnung
   (Entscheidung 07.12.2026), sonst endet er zum letzten gesicherten Zeitpunkt.
3. **Erkennung** (F-02, F-14): RFID-Scans ab `rfid_fenster_s` vor dem Anstecken bis zum Abstecken.
   Vorrang hat eine Fahrzeugkennung der Wallbox (`<a>_fahrzeugkennung`, Merkmal der Art
   `fahrzeugkennung`). Eine Karte mit Fahrzeug ordnet zu, außer das Fahrzeug lädt schon an einem
   anderen Ladepunkt (dann nur Hinweis); eine Karte ohne Fahrzeug ist eine Gastkennung; eine
   unbekannte Karte wird ignoriert. Ein Fahrzeug ohne Fahrzeugplatz lädt wie ein Gast. Ist der Vorgang einem Fahrzeug zugeordnet,
   ergibt eine andere Fahrzeugkarte nur einen Hinweis.
4. **Zulassung** nach dem Zugang des HEMS-Ladepunkts: Fahrzeug immer, Gast nur bei „Frei“.
5. **Rückmeldung an das HEMS** je `p`: Felder des Protokolls, Grenzen mit denen des Fahrzeugplatzes
   verrechnet, Freigabe nur wenn Provider, Zulassung und Fahrzeugfreigabe zustimmen, dazu
   Zuordnungsart und Fahrzeugwerte (HEMS–EVMS „Profilhelfer und Übergabe“). Eine neue EVMS-
   `zuordnung_id` entsteht bei jedem neuen Vorgang, jeder Erkennung und jedem Prozessstart.
6. **Budget an den Provider** (`anschluesse`): Betrag aus dem HEMS-Helfer (Pflicht 4), solange das
   HEMS lebt und in `ladeziele` Weg `evms` und die eigene Zuordnung bestätigt. Das EVMS kürzt auf
   das wirksame Maximum, erhöht nie. Eine 0 im HEMS-Commit stoppt sofort.

Bewusst ohne Netzwerkzugriff: `ha_link.py` liest die Zustände und veröffentlicht das Ergebnis.
RFID-Kennungen erscheinen nie im Log und nie in einer Ausgabe.
"""

from __future__ import annotations

import logging
import math
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from store import Store

log = logging.getLogger(__name__)

PROVIDER_ENTITY = "sensor.wallbox_provider_schnittstelle"
HEMS_ENTITY = "sensor.hems_schnittstelle"
INTERFACE_ENTITY = "sensor.evms_schnittstelle"
PROTOCOL_VERSION = 1
CYCLE_INTERVAL_S = 10
FALLBACK_TIMEOUT_S = 90.0
TIMEOUT_FACTOR = 3
DEFAULT_SCAN_WINDOW_S = 120
SCAN_KEEP_S = 1800
PLAN_OPTIONS = {"Überschuss": "ueberschuss", "Schnell": "schnell"}
_INVALID_STATES = frozenset({"unknown", "unavailable"})

State = tuple[str, Mapping[str, Any]] | None  # (State, Attribute) oder None = Entität fehlt


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _valid(state: State) -> bool:
    return state is not None and state[0] not in _INVALID_STATES


def _new_id() -> str:
    return secrets.token_hex(8)


class Heartbeat:
    """Lebenszeichen einer Gegenstelle (wie im Provider, `heartbeat.py`): frisch erst nach einer
    nach dem Start gesehenen Zähleränderung, Frist 3 × Intervall, sonst 90 s."""

    def __init__(self, counter_key: str, interval_key: str, clock: Callable[[], float]) -> None:
        self._counter_key, self._interval_key, self._clock = counter_key, interval_key, clock
        self._started = False
        self._last: str | None = None
        self._changed_at: float | None = None
        self._interval: float | None = None

    def observe(self, state: State) -> None:
        attrs = state[1] if state else {}
        counter = attrs.get(self._counter_key)
        value = str(counter) if _valid(state) and counter is not None else None
        interval = _number(attrs.get(self._interval_key))
        self._interval = interval if interval and interval > 0 else None
        if not self._started:
            self._started, self._last = True, value
            return
        if value is not None and value != self._last:
            self._changed_at = self._clock()
        self._last = value

    def is_fresh(self) -> bool:
        if self._last is None or self._changed_at is None:
            return False
        limit = TIMEOUT_FACTOR * self._interval if self._interval else FALLBACK_TIMEOUT_S
        return self._clock() - self._changed_at <= limit


@dataclass
class LinkState:
    """Laufzeit eines Paars; was den Neustart überleben muss, liegt in der Ablage."""

    prefix: str
    connector: str
    sample: tuple | None = None
    counter: int = 0
    assignment: str = field(default_factory=_new_id)
    assignment_key: tuple | None = None
    checked_restart: bool = False
    scans: list[tuple[str, str, float]] = field(default_factory=list)  # (scan_id, Kennung, Empfang)
    seen_scans: set[str] = field(default_factory=set)
    status: dict[str, Any] = field(default_factory=dict)


class ChargingEngine:
    def __init__(self, store: Store, *, scan_window_s: float = DEFAULT_SCAN_WINDOW_S,
                 mono: Callable[[], float] = time.monotonic,
                 wall: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self.store = store
        self.scan_window_s = scan_window_s
        self._mono, self._wall = mono, wall
        self.instance_id = _new_id()
        self.hems = Heartbeat("zyklus_zaehler", "zyklus_intervall_s", mono)
        self._links: dict[str, LinkState] = {}

    # ------------------------------------------------------------------
    # Was gelesen werden muss
    # ------------------------------------------------------------------

    def needed_entities(self) -> list[str]:
        ids = [PROVIDER_ENTITY, HEMS_ENTITY]
        for prefix, connector in self.store.links().items():
            ids.append(f"input_number.ems_{prefix}_anforderung_leistung_w")
            session = self.store.running(connector)
            place = self.store.current_place(session["fahrzeug_id"]) if session and session["fahrzeug_id"] else None
            if place:
                ids += place_entities(place).values()
        return ids

    # ------------------------------------------------------------------
    # Ein Zyklus
    # ------------------------------------------------------------------

    def step(self, states: Mapping[str, State]) -> tuple[str, dict[str, Any]]:
        """Zustände lesen, Vorgänge führen; Ergebnis ist State und Attribute der EVMS-Schnittstelle."""
        provider = states.get(PROVIDER_ENTITY)
        hems = states.get(HEMS_ENTITY)
        self.hems.observe(hems)
        hems_fresh = self.hems.is_fresh()
        targets = ((hems[1] if hems else {}) or {}).get("ladeziele") or {}

        links = self.store.links()
        for prefix in list(self._links):
            if prefix not in links or self._links[prefix].connector != links[prefix]:
                del self._links[prefix]
        attributes: dict[str, Any] = {"ladevertrag_version": PROTOCOL_VERSION, "instanz_id": self.instance_id}
        connectors: dict[str, Any] = {}
        for prefix, connector in sorted(links.items()):
            link = self._links.setdefault(prefix, LinkState(prefix, connector))
            target = targets.get(prefix) if isinstance(targets, dict) else None
            feedback, budget = self._link(link, provider, target if isinstance(target, Mapping) else None,
                                          states, hems_fresh)
            attributes.update({f"{prefix}_{key}": value for key, value in feedback.items()})
            if budget is not None:
                connectors[connector] = budget
        attributes["anschluesse"] = connectors
        return ",".join(sorted(links)), attributes

    def link_status(self) -> list[dict[str, Any]]:
        return [dict(link.status, prefix=link.prefix, anschluss=link.connector)
                for link in sorted(self._links.values(), key=lambda link: link.prefix)]

    # ------------------------------------------------------------------

    def _link(self, link: LinkState, provider: State, target: Mapping[str, Any] | None,
              states: Mapping[str, State], hems_fresh: bool) -> tuple[dict[str, Any], dict[str, Any] | None]:
        a = link.connector
        attrs = provider[1] if provider else {}
        instance = attrs.get("instanz_id")
        p_assignment = attrs.get(f"{a}_zuordnung_id")
        p_counter = attrs.get(f"{a}_rueckmeldung_zaehler")
        provider_ok = (_valid(provider) and attrs.get("ladevertrag_version") == PROTOCOL_VERSION
                       and isinstance(instance, str) and instance and isinstance(p_assignment, str)
                       and p_assignment and type(p_counter) is int)
        connected = attrs.get(f"{a}_verbunden") if provider_ok else None
        session = self.store.running(a)
        reason: str | None = None

        if not provider_ok:
            reason = "Wallbox meldet keine gültigen Werte"
        else:
            sample = (instance, p_assignment, p_counter)
            if sample != link.sample:
                link.sample = sample
                link.counter += 1
            self._collect_scan(link, attrs.get(f"{a}_rfid_scan"))
            session = self._track_session(link, session, connected, p_assignment)
            if attrs.get(f"{a}_befehlsweg") != "evms":
                reason = "Wallbox ist im Provider nicht auf „Skytech EVMS“ gestellt"
            elif connected is None:
                reason = "Steckzustand der Wallbox unbekannt"
            elif connected is not True:
                reason = "Kein Fahrzeug angesteckt"

        access = (target or {}).get("zugang")
        if session is not None:
            code = attrs.get(f"{a}_fahrzeugkennung") if provider_ok else None
            session = self._recognise(link, session, code if isinstance(code, str) and code else None)
        # Ein bekanntes Fahrzeug ohne Fahrzeugplatz lädt wie ein Gast (Ladepunktprofil, nur
        # Ladepunktfreigabe); in der Historie bleibt es beim Fahrzeug (Entscheidung 08.12.2026).
        known = self.store.vehicle(session["fahrzeug_id"]) if session is not None else None
        place = self.store.current_place(known["fahrzeug_id"]) if known else None
        art = "keine"
        if known and place:
            art = "fahrzeug"
        elif known or (session is not None and access == "frei"):
            art = "gast"
        if reason is None and art == "keine":
            reason = "Fahrzeug nicht erkannt – bitte RFID-Karte vorhalten"
        if session is not None and art != "keine" and session["zulassung"] is None:
            session = self.store.update_session(a, zulassung="fahrzeug" if known else "gast")

        vehicle = known if art == "fahrzeug" else None
        values = self._place_values(place, states) if vehicle else None

        minimum = _number(attrs.get(f"{a}_minimum_w"))
        maximum = _number(attrs.get(f"{a}_maximum_w"))
        if art == "fahrzeug" and reason is None:
            if values["freigabe"] is not True:
                reason = "Fahrzeug nicht freigegeben" if values["freigabe"] is False else "Fahrzeugfreigabe fehlt"
            elif values["min_technisch_w"] is None or values["max_technisch_w"] is None:
                reason = "Leistungsgrenze des Fahrzeugplatzes fehlt"
        if values and minimum is not None and maximum is not None \
                and values["min_technisch_w"] is not None and values["max_technisch_w"] is not None:
            minimum = max(minimum, values["min_technisch_w"])
            maximum = min(maximum, values["max_technisch_w"])
        release = attrs.get(f"{a}_freigabe") is True
        if reason is None and not release:
            provider_reason = attrs.get(f"{a}_sperrgrund")
            reason = provider_reason if isinstance(provider_reason, str) and provider_reason else "Wallbox gesperrt"

        key = (p_assignment, session["vorgang_id"] if session else None, art,
               session["fahrzeug_id"] if session else None)
        if key != link.assignment_key:
            link.assignment_key, link.assignment = key, _new_id()

        feedback: dict[str, Any] = {
            "rueckmeldung_zaehler": link.counter, "zuordnung_id": link.assignment,
            "freigabe": reason is None, "sperrgrund": reason,
            "zuordnung_art": art, "fahrzeugplatz": place,
            "fahrzeug_name": vehicle["name"] if vehicle else None,
            "fahrzeug_ladeplan": values["ladeplan"] if values else None,
            "fahrzeug_prioritat": values["prioritat"] if values else None,
        }
        actual = _number(attrs.get(f"{a}_istleistung_w"))
        for name, value in (("istleistung_w", actual), ("minimum_w", minimum), ("maximum_w", maximum)):
            if value is not None and value >= 0:
                feedback[name] = value
        energy = _number(attrs.get(f"{a}_energie_wh"))
        if energy is not None and energy >= 0:
            feedback["energie_wh"] = energy

        budget_w = self._budget(link, target, states, hems_fresh, reason is None, maximum)
        link.status = {"verbunden": connected, "zuordnung_art": art, "fahrzeug_name": known["name"] if known else None,
                       "fahrzeugplatz": place, "freigabe": reason is None, "sperrgrund": reason,
                       "budget_w": budget_w, "istleistung_w": actual,
                       "vorgang_beginn": session["beginn"] if session else None,
                       "hinweis": session["hinweis"] if session else None,
                       "hems_lebenszeichen": hems_fresh, "provider_ok": bool(provider_ok)}
        budget = ({"zuordnung_id": p_assignment, "leistung_w": budget_w, "hems_prefix": link.prefix}
                  if provider_ok else None)
        return feedback, budget

    def _budget(self, link: LinkState, target: Mapping[str, Any] | None, states: Mapping[str, State],
                hems_fresh: bool, released: bool, maximum: float | None) -> float:
        """Pflicht 4: Betrag aus dem Helfer; Weg, Zuordnung und Lebenszeichen müssen stimmen."""
        if not (released and hems_fresh and target and target.get("anbindung") == "evms"
                and target.get("zuordnung_id") == link.assignment):
            return 0.0
        committed = _number(target.get("leistung_w"))
        helper = states.get(f"input_number.ems_{link.prefix}_anforderung_leistung_w")
        value = _number(helper[0]) if _valid(helper) else None
        if committed is None or committed <= 0 or value is None or value <= 0:
            return 0.0
        if maximum is not None:
            value = min(value, maximum)  # EVMS kürzt, erhöht nie.
        return float(math.floor(value))

    # ------------------------------------------------------------------
    # Vorgang und Erkennung
    # ------------------------------------------------------------------

    def _track_session(self, link: LinkState, session: dict[str, Any] | None, connected: Any,
                       p_assignment: str) -> dict[str, Any] | None:
        a = link.connector
        if not link.checked_restart:
            link.checked_restart = True
            if session is not None and not (connected is True and session["provider_zuordnung"] == p_assignment):
                log.info("EVMS [%s] Vorgang %s nach Neustart beendet.", link.prefix, session["vorgang_id"])
                self.store.end_session(a, at=session["zuletzt_gesehen"])
                session = None
            elif session is not None:
                log.info("EVMS [%s] Vorgang %s nach Neustart fortgesetzt.", link.prefix, session["vorgang_id"])
        if session is not None and (connected is False or
                                    (connected is True and session["provider_zuordnung"] != p_assignment)):
            self.store.end_session(a)
            log.info("EVMS [%s] Vorgang %s beendet.", link.prefix, session["vorgang_id"])
            session = None
        if session is None and connected is True:
            session = self.store.start_session(a, link.prefix, p_assignment)
            log.info("EVMS [%s] Vorgang %s begonnen.", link.prefix, session["vorgang_id"])
        if session is not None:
            self.store.seen(a)
        return session

    def _collect_scan(self, link: LinkState, scan: Any) -> None:
        now = self._mono()
        link.scans = [entry for entry in link.scans if now - entry[2] <= SCAN_KEEP_S]
        if not isinstance(scan, Mapping):
            return
        scan_id, code = scan.get("scan_id"), scan.get("kennung")
        if not isinstance(scan_id, str) or not isinstance(code, str) or not code or scan_id in link.seen_scans:
            return
        link.seen_scans.add(scan_id)
        link.scans.append((scan_id, code, now))

    def _recognise(self, link: LinkState, session: dict[str, Any], code: str | None) -> dict[str, Any]:
        """Fahrzeugkennung der Wallbox vor RFID (Entscheidung 21.10. und 08.12.2026); Scans im Fenster
        auswerten, jeder Scan zählt einmal je Vorgang."""
        if code is not None:
            feature = self.store.feature_by_code(code, art="fahrzeugkennung")
            vehicle = feature.get("fahrzeug_id") if feature else None
            if vehicle and vehicle != session["fahrzeug_id"]:
                fields: dict[str, Any] = {"fahrzeug_id": vehicle, "merkmal_id": feature["merkmal_id"],
                                          "erkannt_durch": "fahrzeugkennung", "hinweis": None}
                if session["zulassung"] == "gast" and not session["fahrzeug_id"]:
                    fields["erkannt_ab"] = self._wall().astimezone(timezone.utc).isoformat()
                log.info("EVMS [%s] Vorgang %s per Fahrzeugkennung: Fahrzeug %s.", link.prefix,
                         session["vorgang_id"], vehicle)
                session = self.store.update_session(link.connector, **fields)
        begin_wall = datetime.fromisoformat(session["beginn"])
        age_at_begin = (self._wall() - begin_wall).total_seconds()
        earliest = self._mono() - age_at_begin - self.scan_window_s
        used = set(session.get("scans_genutzt") or [])
        for scan_id, card, received in link.scans:
            if received < earliest or scan_id in used:
                continue
            used.add(scan_id)
            session = self.store.update_session(link.connector, scans_genutzt=sorted(used))
            session = self._apply_card(link, session, card)
        return session

    def _apply_card(self, link: LinkState, session: dict[str, Any], code: str) -> dict[str, Any]:
        feature = self.store.feature_by_code(code, art="rfid")
        if feature is None:
            # Unbekannte Karten werden ignoriert (Entscheidung 08.12.2026); angelegt wird nur von Hand.
            log.info("EVMS [%s] unbekannte Karte gelesen – ignoriert.", link.prefix)
            return session
        vehicle = feature.get("fahrzeug_id")
        if session["fahrzeug_id"]:
            if vehicle and vehicle != session["fahrzeug_id"]:
                other = (self.store.vehicle(vehicle) or {}).get("name", vehicle)
                return self.store.update_session(
                    link.connector, hinweis=f"Karte von {other} gelesen – Vorgang bleibt zugeordnet")
            return session
        if vehicle:
            elsewhere = next((s for s in self.store.running_all() if s["anschluss"] != link.connector
                              and s["fahrzeug_id"] == vehicle), None)
            if elsewhere is not None:
                # Dieselbe Karte an zwei Ladepunkten: das Fahrzeug bleibt beim ersten Vorgang.
                other = (self.store.vehicle(vehicle) or {}).get("name", vehicle)
                return self.store.update_session(
                    link.connector, hinweis=f"Karte von {other} gelesen, das Fahrzeug lädt schon an "
                                            f"{elsewhere['ladepunkt']} – nicht zugeordnet")
            fields: dict[str, Any] = {"fahrzeug_id": vehicle, "merkmal_id": feature["merkmal_id"],
                                      "erkannt_durch": "rfid"}
            if session["zulassung"] == "gast":
                fields["erkannt_ab"] = self._wall().astimezone(timezone.utc).isoformat()
            log.info("EVMS [%s] Vorgang %s erkannt: Fahrzeug %s.", link.prefix, session["vorgang_id"], vehicle)
            return self.store.update_session(link.connector, **fields)
        if session["merkmal_id"] is None:
            return self.store.update_session(link.connector, merkmal_id=feature["merkmal_id"])
        return session

    # ------------------------------------------------------------------
    # Fahrzeugplatz
    # ------------------------------------------------------------------

    def _place_values(self, place: str, states: Mapping[str, State]) -> dict[str, Any]:
        """Helfer des Platzes, bei fehlendem oder ungültigem Helfer der EVMS-Ersatzwert; Freigabe nie ersetzt."""
        entities = place_entities(place)
        fallback = self.store.place_fallbacks().get(place, {})

        def read(name: str) -> State:
            state = states.get(entities[name])
            return state if _valid(state) else None

        plan_state = read("ladeplan")
        plan = PLAN_OPTIONS.get(plan_state[0]) if plan_state else None
        values: dict[str, Any] = {"ladeplan": plan if plan else fallback.get("ladeplan")}
        prio_state = read("prioritat")
        prio = _number(prio_state[0]) if prio_state else None
        if prio is None or not prio.is_integer():
            prio = _number(fallback.get("prioritat"))
        values["prioritat"] = int(prio) if prio is not None and prio.is_integer() else None
        for name in ("min_technisch_w", "max_technisch_w"):
            state = read(name)
            number = _number(state[0]) if state else None
            if number is None or number < 0:
                number = _number(fallback.get(name))
            values[name] = number if number is not None and number >= 0 else None
        release = read("freigabe")
        values["freigabe"] = None if release is None else release[0] == "on"
        return values


def place_entities(place: str) -> dict[str, str]:
    return {"ladeplan": f"input_select.evms_{place}_ladeplan",
            "prioritat": f"input_number.evms_{place}_prioritat",
            "min_technisch_w": f"input_number.evms_{place}_min_technisch_w",
            "max_technisch_w": f"input_number.evms_{place}_max_technisch_w",
            "freigabe": f"input_boolean.evms_{place}_freigabe"}


def scan_window(seconds: Any) -> float:
    value = _number(seconds)
    return value if value is not None and 0 <= value <= 3600 else DEFAULT_SCAN_WINDOW_S
