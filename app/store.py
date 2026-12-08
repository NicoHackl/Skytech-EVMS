"""Lokale, führende Ablage des EVMS in /data (Vertrag contract_evms_data_insight 0.8, F-09).

Fahrzeuge, Erkennungsmerkmale, Fahrzeugplätze, Ladevorgänge, die Verknüpfung der HEMS-Ladepunkte
mit den Provider-Anschlüssen und die Ersatzwerte der Fahrzeugplätze liegen hier; Data Insight
erhält eine Kopie der Fahrzeuge, Merkmale, Plätze und Vorgänge. Jede Änderung erhöht die Revision des Objekts und landet im Postausgang, bis Data
Insight sie bestätigt. Der Postausgang hält bis 30 Tage; danach bleibt je Objekt nur die
jüngste Revision (EVMS hält keine Energie, deshalb geht dabei nichts verloren).

RFID-Kennungen (`kennung`) bleiben ausschließlich lokal und werden nie übertragen oder geloggt.
"""

from __future__ import annotations

import copy
import json
import math
import os
import re
import secrets
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

STORE_FILENAME = "evms.json"
OUTBOX_MAX_AGE = timedelta(days=30)
OUTBOX_WARN_AGE = timedelta(days=25)
MERKMAL_ARTEN = ("rfid", "fahrzeugkennung")
LADEPLAENE = ("ueberschuss", "schnell")
SEEN_SAVE_INTERVAL = timedelta(seconds=60)
# Felder eines Vorgangs, die nach Data Insight gehen; alles andere bleibt lokal.
SESSION_RECORD_KEYS = frozenset({"ladepunkt", "beginn", "ende", "zulassung", "fahrzeug_id", "merkmal_id",
                                 "erkannt_ab", "korrektur_grund", "korrigiert_von"})
_PLATZ_RE = re.compile(r"^[a-z0-9_]+$")
_TEXT_MAX = 120


class StoreError(ValueError):
    """Ungültige Eingabe; `field_errors` wie in der API."""

    def __init__(self, message: str, field_errors: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.field_errors = field_errors or {}


class NotFound(LookupError):
    """Objekt gibt es nicht."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat()


def _text(body: dict[str, Any], key: str, errors: dict[str, str], *, required: bool = False) -> str | None:
    value = body.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            errors[key] = "Pflichtfeld."
        return None
    if not isinstance(value, str) or len(value.strip()) > _TEXT_MAX:
        errors[key] = f"Text bis {_TEXT_MAX} Zeichen erwartet."
        return None
    return value.strip()


def _moment(value: Any, key: str, errors: dict[str, str]) -> datetime | None:
    if not isinstance(value, str):
        errors[key] = "Zeitpunkt erwartet."
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors[key] = "Zeitpunkt erwartet."
        return None
    if moment.tzinfo is None:
        errors[key] = "Zeitpunkt mit Zeitzone erwartet."
        return None
    return moment


def _empty() -> dict[str, Any]:
    return {"fahrzeuge": {}, "merkmale": {}, "plaetze": [], "postausgang": [],
            "ladepunkte": {}, "platz_ersatz": {}, "vorgaenge": {}, "laufend": {}}


class Store:
    """JSON-Datei mit atomarem Schreiben. Nicht nebenläufig benutzt: ein Prozess, eine Ereignisschleife."""

    def __init__(self, directory: Path, clock: Callable[[], datetime] = _now) -> None:
        self._path = Path(directory) / STORE_FILENAME
        self._clock = clock
        self.file_error: str | None = None
        self._data = self._load()

    # ------------------------------------------------------------------
    # Datei
    # ------------------------------------------------------------------

    def _load(self) -> dict[str, Any]:
        if not self._path.exists():
            return _empty()
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            # Nie still überschreiben: die Datei ist führend. Lesend weiterlaufen, Fehler zeigen.
            self.file_error = f"{STORE_FILENAME} unlesbar: {type(exc).__name__}"
            return _empty()
        base = _empty()
        base.update({key: data.get(key, base[key]) for key in base})
        return base

    def _save(self) -> None:
        if self.file_error:
            raise StoreError(f"Speichern gesperrt, weil {self.file_error}.")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".evms-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self._data, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self._path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def _number(self, body: dict[str, Any], key: str, errors: dict[str, str], low: float, high: float) -> float | None:
        value = body.get(key)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
                or not low <= value <= high:
            errors[key] = f"Zahl von {low:g} bis {high:g} oder leer."
            return None
        return float(value)

    def _queue(self, entry: dict[str, Any]) -> None:
        self._data["postausgang"].append({**entry, "erstellt": _iso(self._clock())})

    # ------------------------------------------------------------------
    # Fahrzeuge
    # ------------------------------------------------------------------

    def vehicles(self) -> list[dict[str, Any]]:
        return sorted((copy.deepcopy(v) for v in self._data["fahrzeuge"].values()),
                      key=lambda v: (v["archiviert"], v["name"].lower()))

    def _vehicle_fields(self, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        errors: dict[str, str] = {}
        fields: dict[str, Any] = {"name": _text(body, "name", errors, required=True)}
        for key in ("kennzeichen", "hersteller_modell", "icon", "farbe"):
            fields[key] = _text(body, key, errors)
        capacity = body.get("kapazitaet_kwh")
        if capacity is not None and (isinstance(capacity, bool) or not isinstance(capacity, (int, float))
                                     or not math.isfinite(capacity) or not 0 <= capacity <= 500):
            errors["kapazitaet_kwh"] = "Zahl von 0 bis 500 kWh oder leer."
        fields["kapazitaet_kwh"] = None if capacity is None or "kapazitaet_kwh" in errors else float(capacity)
        archived = body.get("archiviert", False)
        if not isinstance(archived, bool):
            errors["archiviert"] = "true oder false erwartet."
        fields["archiviert"] = archived is True
        if errors:
            raise StoreError("Fahrzeug ungültig.", errors)
        return fields

    def save_vehicle(self, vehicle_id: str | None, body: Any) -> dict[str, Any]:
        fields = self._vehicle_fields(body)
        if vehicle_id is None:
            vehicle_id = f"f_{secrets.token_hex(4)}"
            current = {"fahrzeug_id": vehicle_id, "revision": 0}
        else:
            if vehicle_id not in self._data["fahrzeuge"]:
                raise NotFound(vehicle_id)
            current = self._data["fahrzeuge"][vehicle_id]
            if all(current.get(key) == value for key, value in fields.items()):
                return copy.deepcopy(current)
        vehicle = {**current, **fields, "revision": current["revision"] + 1}
        self._data["fahrzeuge"][vehicle_id] = vehicle
        self._queue({"art": "fahrzeug", "id": vehicle_id, "revision": vehicle["revision"],
                     "daten": {key: vehicle[key] for key in fields}})
        self._save()
        return copy.deepcopy(vehicle)

    # ------------------------------------------------------------------
    # Erkennungsmerkmale
    # ------------------------------------------------------------------

    def features(self) -> list[dict[str, Any]]:
        """Merkmale ohne rohe Kennung: die Oberfläche zeigt nur, ob eine hinterlegt ist."""
        result = []
        for feature in self._data["merkmale"].values():
            public = {key: value for key, value in feature.items() if key != "kennung"}
            public["kennung_hinterlegt"] = bool(feature.get("kennung"))
            result.append(public)
        return sorted(result, key=lambda f: f["name"].lower())

    def save_feature(self, feature_id: str | None, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        errors: dict[str, str] = {}
        art = body.get("art")
        if art not in MERKMAL_ARTEN:
            errors["art"] = "rfid oder fahrzeugkennung."
        name = _text(body, "name", errors, required=True)
        vehicle = body.get("fahrzeug_id")
        if vehicle is not None and vehicle not in self._data["fahrzeuge"]:
            errors["fahrzeug_id"] = "Unbekanntes Fahrzeug."
        kennung = _text(body, "kennung", errors)
        if errors:
            raise StoreError("Merkmal ungültig.", errors)
        if feature_id is None:
            feature_id = f"m_{secrets.token_hex(4)}"
            current: dict[str, Any] = {"merkmal_id": feature_id, "revision": 0}
        elif feature_id not in self._data["merkmale"]:
            raise NotFound(feature_id)
        else:
            current = self._data["merkmale"][feature_id]
        fields = {"art": art, "name": name, "fahrzeug_id": vehicle}
        changed_vehicle = current.get("fahrzeug_id", "__neu__") != vehicle
        feature = {**current, **fields,
                   "gueltig_ab": _iso(self._clock()) if changed_vehicle else current["gueltig_ab"]}
        if kennung is not None:
            feature["kennung"] = kennung
        if all(current.get(key) == feature.get(key) for key in ("art", "name", "fahrzeug_id", "kennung")):
            return self._public_feature(current)
        feature["revision"] = current["revision"] + 1
        self._data["merkmale"][feature_id] = feature
        self._queue({"art": "merkmal", "id": feature_id, "revision": feature["revision"],
                     "daten": {**fields, "gueltig_ab": feature["gueltig_ab"]}})
        self._save()
        return self._public_feature(feature)

    def feature_by_code(self, code: str, art: str = "rfid") -> dict[str, Any] | None:
        """Merkmal einer Art zu einer gelesenen Kennung (exakt, Länge und führende Nullen zählen)."""
        for feature in self._data["merkmale"].values():
            if feature.get("art") == art and feature.get("kennung") == code:
                return copy.deepcopy(feature)
        return None

    @staticmethod
    def _public_feature(feature: dict[str, Any]) -> dict[str, Any]:
        public = {key: value for key, value in feature.items() if key != "kennung"}
        public["kennung_hinterlegt"] = bool(feature.get("kennung"))
        return public

    # ------------------------------------------------------------------
    # Fahrzeugplätze
    # ------------------------------------------------------------------

    def places(self) -> list[dict[str, Any]]:
        """Je Platz die aktuelle Zuordnung samt Verlauf, neueste zuerst."""
        by_place: dict[str, list[dict[str, Any]]] = {}
        for entry in self._data["plaetze"]:
            by_place.setdefault(entry["platz"], []).append(dict(entry))
        result = []
        for place, history in sorted(by_place.items()):
            history.sort(key=lambda e: e["gueltig_ab"], reverse=True)
            result.append({"platz": place, "fahrzeug_id": history[0]["fahrzeug_id"], "verlauf": history})
        return result

    def assign_place(self, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        errors: dict[str, str] = {}
        place = body.get("platz")
        if not isinstance(place, str) or not _PLATZ_RE.match(place):
            errors["platz"] = "Kleinbuchstaben, Ziffern und Unterstriche, z. B. fahrzeug1."
        vehicle = body.get("fahrzeug_id")
        if vehicle is not None and vehicle not in self._data["fahrzeuge"]:
            errors["fahrzeug_id"] = "Unbekanntes Fahrzeug."
        moment = _moment(body["gueltig_ab"], "gueltig_ab", errors) if body.get("gueltig_ab") else self._clock()
        if errors:
            raise StoreError("Zuordnung ungültig.", errors)
        assert moment is not None
        if vehicle is not None:
            # 1:1 je Zeitraum: dasselbe Fahrzeug darf nicht gleichzeitig auf zwei Plätzen stehen.
            for other in self.places():
                if other["platz"] != place and other["fahrzeug_id"] == vehicle:
                    raise StoreError("Fahrzeug ist bereits einem anderen Platz zugeordnet.",
                                     {"fahrzeug_id": f"Steht schon auf {other['platz']}."})
        entry = {"platz": place, "fahrzeug_id": vehicle, "gueltig_ab": _iso(moment)}
        if entry in self._data["plaetze"]:
            return entry
        self._data["plaetze"].append(entry)
        self._queue({"art": "platz", "id": place, "daten": entry})
        self._save()
        return entry

    def current_place(self, vehicle_id: str) -> str | None:
        """Platz, auf dem das Fahrzeug jetzt steht, sonst None."""
        for place in self.places():
            if place["fahrzeug_id"] == vehicle_id:
                return place["platz"]
        return None

    def vehicle(self, vehicle_id: str | None) -> dict[str, Any] | None:
        return copy.deepcopy(self._data["fahrzeuge"].get(vehicle_id)) if vehicle_id else None

    def next_free_place(self) -> str:
        """Nächster freier Platz `fahrzeugN` für die Ersteinrichtung."""
        taken = {place["platz"] for place in self.places() if place["fahrzeug_id"]}
        free = sorted((place["platz"] for place in self.places() if not place["fahrzeug_id"]
                       and re.fullmatch(r"fahrzeug\d+", place["platz"])), key=lambda p: int(p[8:]))
        if free:
            return free[0]
        number = 1
        while f"fahrzeug{number}" in taken:
            number += 1
        return f"fahrzeug{number}"

    def place_fallbacks(self) -> dict[str, dict[str, Any]]:
        return copy.deepcopy(self._data["platz_ersatz"])

    def save_place_fallback(self, place: str, body: Any) -> dict[str, Any]:
        """Ersatzwerte eines Fahrzeugplatzes, falls dessen Helfer fehlen (P5b). Eine Freigabe wird nie ersetzt."""
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        errors: dict[str, str] = {}
        if not _PLATZ_RE.match(place or ""):
            errors["platz"] = "Kleinbuchstaben, Ziffern und Unterstriche, z. B. fahrzeug1."
        plan = body.get("ladeplan")
        if plan is not None and plan not in LADEPLAENE:
            errors["ladeplan"] = "ueberschuss, schnell oder leer."
        values = {"ladeplan": plan if "ladeplan" not in errors else None,
                  "prioritat": self._number(body, "prioritat", errors, 0, 1000),
                  "min_technisch_w": self._number(body, "min_technisch_w", errors, 0, 50000),
                  "max_technisch_w": self._number(body, "max_technisch_w", errors, 0, 50000)}
        if values["prioritat"] is not None and not float(values["prioritat"]).is_integer():
            errors["prioritat"] = "Ganze Zahl erwartet."
        low, high = values["min_technisch_w"], values["max_technisch_w"]
        if low is not None and high is not None and high and low > high:
            errors["max_technisch_w"] = "Maximum unter dem Minimum."
        if errors:
            raise StoreError("Ersatzwerte ungültig.", errors)
        if values["prioritat"] is not None:
            values["prioritat"] = int(values["prioritat"])
        self._data["platz_ersatz"][place] = values
        self._save()
        return {"platz": place, **values}

    # ------------------------------------------------------------------
    # Ladepunkte: HEMS-Präfix ↔ Provider-Anschluss
    # ------------------------------------------------------------------

    def links(self) -> dict[str, str]:
        """HEMS-Präfix → Anschluss-Präfix im Provider."""
        return {prefix: entry["anschluss"] for prefix, entry in self._data["ladepunkte"].items()}

    def save_link(self, prefix: str, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        errors: dict[str, str] = {}
        if not _PLATZ_RE.match(prefix or ""):
            errors["prefix"] = "HEMS-Gerätename aus Kleinbuchstaben, Ziffern und Unterstrichen."
        connector = body.get("anschluss")
        if connector is not None and (not isinstance(connector, str) or not _PLATZ_RE.match(connector)):
            errors["anschluss"] = "Anschluss-Präfix aus dem Provider, z. B. goe_garage."
        elif connector is not None:
            for other, entry in self._data["ladepunkte"].items():
                if other != prefix and entry["anschluss"] == connector:
                    errors["anschluss"] = f"Schon mit {other} verknüpft."
        if errors:
            raise StoreError("Verknüpfung ungültig.", errors)
        if connector is None:
            self._data["ladepunkte"].pop(prefix, None)
        else:
            self._data["ladepunkte"][prefix] = {"anschluss": connector}
        self._save()
        return {"prefix": prefix, "anschluss": connector}

    # ------------------------------------------------------------------
    # Ladevorgänge
    # ------------------------------------------------------------------

    def running_all(self) -> list[dict[str, Any]]:
        return copy.deepcopy(list(self._data["laufend"].values()))

    def running(self, connector: str) -> dict[str, Any] | None:
        """Laufender Vorgang eines Anschlusses (überlebt den Neustart, P5b Wiederanlauf)."""
        return copy.deepcopy(self._data["laufend"].get(connector))

    def start_session(self, connector: str, prefix: str, provider_assignment: str) -> dict[str, Any]:
        now = _iso(self._clock())
        session = {"vorgang_id": f"v_{secrets.token_hex(6)}", "anschluss": connector, "ladepunkt": prefix,
                   "provider_zuordnung": provider_assignment, "beginn": now, "ende": None, "zulassung": None,
                   "fahrzeug_id": None, "merkmal_id": None, "erkannt_ab": None, "zuletzt_gesehen": now,
                   "revision": 0, "hinweis": None}
        self._data["laufend"][connector] = session
        self._save()
        return copy.deepcopy(session)

    def update_session(self, connector: str, **fields: Any) -> dict[str, Any]:
        """Felder des laufenden Vorgangs ändern; ab der Zulassung geht jede Änderung nach Data Insight."""
        session = self._data["laufend"][connector]
        changed = {key: value for key, value in fields.items() if session.get(key) != value}
        if not changed:
            return copy.deepcopy(session)
        session.update(changed)
        if session["zulassung"] is not None and set(changed) & SESSION_RECORD_KEYS:
            self._queue_session(session)
        self._save()
        return copy.deepcopy(session)

    def seen(self, connector: str) -> None:
        """Merkt, dass der Vorgang noch läuft; höchstens einmal je Minute in die Datei."""
        session = self._data["laufend"].get(connector)
        if session is None:
            return
        now = self._clock()
        if now - datetime.fromisoformat(session["zuletzt_gesehen"]) >= SEEN_SAVE_INTERVAL:
            session["zuletzt_gesehen"] = _iso(now)
            self._save()

    def end_session(self, connector: str, at: str | None = None) -> dict[str, Any] | None:
        """Vorgang beenden (Abstecken); `at` = letzter gesicherter Zeitpunkt nach einem Neustart."""
        session = self._data["laufend"].pop(connector, None)
        if session is None:
            return None
        session["ende"] = at or _iso(self._clock())
        if session["zulassung"] is not None:
            self._queue_session(session)
        else:
            self._save()
        return copy.deepcopy(session)

    def _queue_session(self, session: dict[str, Any]) -> None:
        session["revision"] += 1
        record = {key: session[key] for key in ("ladepunkt", "beginn", "ende", "zulassung", "fahrzeug_id",
                                                "merkmal_id", "erkannt_ab")}
        for key in ("korrektur_grund", "korrigiert_von"):
            if session.get(key):
                record[key] = session[key]
        self._data["vorgaenge"][session["vorgang_id"]] = {"vorgang_id": session["vorgang_id"],
                                                          "revision": session["revision"], **record}
        self._queue({"art": "vorgang", "id": session["vorgang_id"], "revision": session["revision"],
                     "daten": record})
        self._save()

    def sessions(self, limit: int = 50) -> list[dict[str, Any]]:
        """Übertragene Vorgänge, neueste zuerst."""
        rows = sorted(self._data["vorgaenge"].values(), key=lambda v: v["beginn"], reverse=True)
        return copy.deepcopy(rows[:limit])

    def correct_session(self, session_id: str, body: Any) -> dict[str, Any]:
        """Manuelle Umordnung eines Vorgangs, auch rückwirkend; jede Korrektur ist eine Revision."""
        if not isinstance(body, dict):
            raise StoreError("Objekt erwartet.")
        record = self._data["vorgaenge"].get(session_id)
        if record is None:
            raise NotFound(session_id)
        errors: dict[str, str] = {}
        vehicle = body.get("fahrzeug_id")
        if vehicle is not None and vehicle not in self._data["fahrzeuge"]:
            errors["fahrzeug_id"] = "Unbekanntes Fahrzeug."
        reason = _text(body, "korrektur_grund", errors, required=True)
        if errors:
            raise StoreError("Korrektur ungültig.", errors)
        running = next((s for s in self._data["laufend"].values() if s["vorgang_id"] == session_id), None)
        target = running if running is not None else dict(record)
        if target.get("fahrzeug_id") == vehicle:
            return copy.deepcopy(record)
        target.update({"fahrzeug_id": vehicle, "korrektur_grund": reason, "korrigiert_von": "betreiber"})
        if running is None:
            target["revision"] = record["revision"]
        self._queue_session(target)
        return copy.deepcopy(self._data["vorgaenge"][session_id])

    # ------------------------------------------------------------------
    # Postausgang
    # ------------------------------------------------------------------

    def outbox(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._data["postausgang"])

    def confirm(self, count: int) -> None:
        """Entfernt die ersten `count` bestätigten Einträge."""
        if count:
            del self._data["postausgang"][:count]
            self._save()

    def outbox_status(self) -> dict[str, Any]:
        entries = self._data["postausgang"]
        oldest = min((datetime.fromisoformat(e["erstellt"]) for e in entries), default=None)
        age = self._clock() - oldest if oldest else None
        return {"eintraege": len(entries), "aeltester": _iso(oldest) if oldest else None,
                "warnung": age is not None and age >= OUTBOX_WARN_AGE}

    def compact_outbox(self) -> int:
        """Über 30 Tage: je Fahrzeug oder Merkmal nur die jüngste Revision behalten (F-09 sinngemäß)."""
        entries = self._data["postausgang"]
        oldest = min((datetime.fromisoformat(e["erstellt"]) for e in entries), default=None)
        if oldest is None or self._clock() - oldest < OUTBOX_MAX_AGE:
            return 0
        latest: dict[tuple[str, str], int] = {}
        for index, entry in enumerate(entries):
            if entry["art"] in ("fahrzeug", "merkmal", "vorgang"):
                latest[(entry["art"], entry["id"])] = index
        kept = [entry for index, entry in enumerate(entries)
                if entry["art"] == "platz" or latest[(entry["art"], entry["id"])] == index]
        removed = len(entries) - len(kept)
        if removed:
            self._data["postausgang"] = kept
            self._save()
        return removed
