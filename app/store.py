"""Lokale, führende Ablage des EVMS in /data (Vertrag contract_evms_data_insight 0.8, F-09).

Fahrzeuge, Erkennungsmerkmale und Fahrzeugplätze liegen hier; Data Insight erhält eine
Kopie. Jede Änderung erhöht die Revision des Objekts und landet im Postausgang, bis Data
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
    return {"fahrzeuge": {}, "merkmale": {}, "plaetze": [], "postausgang": []}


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
            if entry["art"] in ("fahrzeug", "merkmal"):
                latest[(entry["art"], entry["id"])] = index
        kept = [entry for index, entry in enumerate(entries)
                if entry["art"] == "platz" or latest[(entry["art"], entry["id"])] == index]
        removed = len(entries) - len(kept)
        if removed:
            self._data["postausgang"] = kept
            self._save()
        return removed
