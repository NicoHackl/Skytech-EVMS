"""Skytech EVMS – Add-on-Dienst.

Verwaltet Fahrzeuge, Erkennungsmerkmale, Fahrzeugplätze und Ladevorgänge lokal in /data und
überträgt sie nach Data Insight (Vertrag contract_evms_data_insight 0.8). Seit P5b vermittelt es
Wattbudgets zwischen HEMS-Ladepunkt und Provider-Anschluss (`charging.py`, `ha_link.py`) und
veröffentlicht `sensor.evms_schnittstelle`.
"""

from __future__ import annotations

import asyncio
import datetime
import json
import logging
import os
from pathlib import Path
from typing import Any

from aiohttp import web

from charging import ChargingEngine, PROVIDER_ENTITY, place_entities, scan_window
from ha_link import HaLink
from store import NotFound, Store, StoreError
from supervisor_client import HaUnavailable, SupervisorClient, evms_charge_points
from insight_client import InsightError
from sync import InsightSync

log = logging.getLogger("evms")

DATA_DIR = Path(os.environ.get("EVMS_DATA_DIR", "/data"))
OPTIONS_PATH = Path(os.environ.get("EVMS_OPTIONS_PATH", str(DATA_DIR / "options.json")))
STATIC_DIR = Path(__file__).parent / "static"
SYNC_INTERVAL_S = 60
PORT = 8099
APP_KEY: web.AppKey = web.AppKey("evms")


def load_options(path: Path = OPTIONS_PATH) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    port = raw.get("insight_port", 5432)
    return {
        "log_level": raw.get("log_level", "info"),
        "insight_host": str(raw.get("insight_host") or "auto"),
        "insight_port": port if isinstance(port, int) and 1 <= port <= 65535 else 5432,
        "insight_password": str(raw.get("insight_password") or ""),
        "rfid_fenster_s": scan_window(raw.get("rfid_fenster_s", 120)),
    }


def json_response(data: Any, status: int = 200) -> web.Response:
    return web.json_response(data, status=status)


def error_response(message: str, status: int, field_errors: dict[str, str] | None = None) -> web.Response:
    body: dict[str, Any] = {"error": message}
    if field_errors:
        body["field_errors"] = field_errors
    return json_response(body, status)


class EvmsApp:
    def __init__(self, store: Store, supervisor: SupervisorClient, options: dict[str, Any]) -> None:
        self.store = store
        self.supervisor = supervisor
        self.options = options

        async def resolve_host() -> str:
            host = options["insight_host"]
            return await supervisor.insight_host() if host == "auto" else host

        self.sync = InsightSync(store, options["insight_password"], options["insight_port"], resolve_host)
        self.engine = ChargingEngine(store, scan_window_s=options["rfid_fenster_s"])
        self.link = HaLink(self.engine, supervisor)
        self._wakeup = asyncio.Event()
        self._task: asyncio.Task | None = None
        self._link_task: asyncio.Task | None = None

    # ------------------------------------------------------------------
    # Hintergrund
    # ------------------------------------------------------------------

    async def _sync_loop(self) -> None:
        while True:
            await self.sync.tick()
            try:
                await asyncio.wait_for(self._wakeup.wait(), timeout=SYNC_INTERVAL_S)
            except asyncio.TimeoutError:
                pass
            self._wakeup.clear()

    async def _on_startup(self, _app: web.Application) -> None:
        self._task = asyncio.create_task(self._sync_loop(), name="insight-sync")
        self._link_task = asyncio.create_task(self.link.run(), name="ladevermittlung")

    async def _on_cleanup(self, _app: web.Application) -> None:
        for task in (self._task, self._link_task):
            if task:
                task.cancel()
        await self.sync.close()
        await self.supervisor.close()

    def _changed(self) -> None:
        """Nach jeder Änderung sofort abgleichen statt bis zu einer Minute zu warten."""
        self._wakeup.set()

    # ------------------------------------------------------------------
    # Routen
    # ------------------------------------------------------------------

    @staticmethod
    async def _body(request: web.Request) -> Any:
        try:
            return await request.json()
        except ValueError:
            raise web.HTTPBadRequest(text='{"error": "Ungültiges JSON."}', content_type="application/json")

    async def handle_index(self, _request: web.Request) -> web.StreamResponse:
        return web.FileResponse(STATIC_DIR / "index.html")

    async def handle_addon(self, _request: web.Request) -> web.Response:
        return json_response(await self.supervisor.addon_link())

    async def handle_status(self, _request: web.Request) -> web.Response:
        return json_response({
            "insight": self.sync.status.as_dict(),
            "postausgang": self.store.outbox_status(),
            "datei_fehler": self.store.file_error,
            "anzahl": {"fahrzeuge": len(self.store.vehicles()), "merkmale": len(self.store.features()),
                       "plaetze": len(self.store.places())},
            "provider_kopplung": bool(self.store.links()),
            "home_assistant": self.link.reachable,
        })

    async def handle_vehicles(self, _request: web.Request) -> web.Response:
        return json_response({"fahrzeuge": self.store.vehicles()})

    async def handle_save_vehicle(self, request: web.Request) -> web.Response:
        vehicle_id = request.match_info.get("vehicle_id")
        try:
            saved = self.store.save_vehicle(vehicle_id, await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        except NotFound:
            return error_response("Fahrzeug nicht gefunden.", 404)
        self._changed()
        return json_response(saved, 200 if vehicle_id else 201)

    async def handle_setup(self, request: web.Request) -> web.Response:
        """Ersteinrichtung eines Fahrzeugs: Merkmal, Platz, Helfer oder Ersatzwerte (Prüfliste)."""
        vehicle = self.store.vehicle(request.match_info["vehicle_id"])
        if vehicle is None:
            return error_response("Fahrzeug nicht gefunden.", 404)
        features = [f for f in self.store.features() if f["fahrzeug_id"] == vehicle["fahrzeug_id"]]
        place = self.store.current_place(vehicle["fahrzeug_id"])
        target = place or self.store.next_free_place()
        fallback = self.store.place_fallbacks().get(target) or {}
        helpers: dict[str, bool | None] = {}
        for name, entity in place_entities(target).items():
            try:
                helpers[name] = await self.supervisor.state(entity) is not None if self.supervisor.available else None
            except HaUnavailable:
                helpers[name] = None
        return json_response({"fahrzeug_id": vehicle["fahrzeug_id"], "platz": place, "platz_vorschlag": target,
                              "merkmale": len(features), "helfer": helpers,
                              "helfer_ids": place_entities(target),
                              "ersatz": {key: fallback.get(key) for key in
                                         ("ladeplan", "prioritat", "min_technisch_w", "max_technisch_w")},
                              "yaml": helper_yaml(target)})

    async def handle_features(self, _request: web.Request) -> web.Response:
        return json_response({"merkmale": self.store.features()})

    async def handle_save_feature(self, request: web.Request) -> web.Response:
        feature_id = request.match_info.get("feature_id")
        try:
            saved = self.store.save_feature(feature_id, await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        except NotFound:
            return error_response("Merkmal nicht gefunden.", 404)
        self._changed()
        return json_response(saved, 200 if feature_id else 201)

    async def handle_places(self, _request: web.Request) -> web.Response:
        fallbacks = self.store.place_fallbacks()
        places = [{**place, "ersatz": fallbacks.get(place["platz"])} for place in self.store.places()]
        return json_response({"plaetze": places, "vorschlag": self.store.next_free_place()})

    async def handle_assign_place(self, request: web.Request) -> web.Response:
        try:
            saved = self.store.assign_place(await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        self._changed()
        return json_response(saved, 201)

    async def handle_charge_points(self, _request: web.Request) -> web.Response:
        """HEMS-Ladepunkte mit Anbindung EVMS, ihre Verknüpfung, der Live-Zustand und die Anschlüsse
        des Providers mit Befehlsweg `evms`."""
        attributes = await self.supervisor.hems_interface()
        links = self.store.links()
        live = {entry["prefix"]: entry for entry in self.engine.link_status()}
        points = evms_charge_points(attributes)
        known = {point["prefix"] for point in points}
        points += [{"prefix": prefix, "ladeplan": None, "profil": None, "zugang": None, "leistung_w": None,
                    "grund": None, "im_hems": False} for prefix in links if prefix not in known]
        for point in points:
            point.setdefault("im_hems", True)
            point["anschluss"] = links.get(point["prefix"])
            point["live"] = live.get(point["prefix"])
        try:
            provider = await self.supervisor.state(PROVIDER_ENTITY)
        except HaUnavailable:
            provider = None
        return json_response({"ladepunkte": points, "hems_erreichbar": attributes is not None,
                              "anschluesse": provider_connectors(provider[1] if provider else None),
                              "provider_erreichbar": provider is not None})

    async def handle_save_link(self, request: web.Request) -> web.Response:
        try:
            saved = self.store.save_link(request.match_info["prefix"], await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        return json_response(saved)

    async def handle_place_fallback(self, request: web.Request) -> web.Response:
        try:
            saved = self.store.save_place_fallback(request.match_info["platz"], await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        return json_response(saved)

    async def handle_sessions(self, _request: web.Request) -> web.Response:
        return json_response({"vorgaenge": self.store.sessions()})

    async def handle_correct_session(self, request: web.Request) -> web.Response:
        try:
            saved = self.store.correct_session(request.match_info["vorgang_id"], await self._body(request))
        except StoreError as exc:
            return error_response(str(exc), 422, exc.field_errors)
        except NotFound:
            return error_response("Ladevorgang nicht gefunden.", 404)
        self._changed()
        return json_response(saved)

    async def handle_summary(self, request: web.Request) -> web.Response:
        """Monatsauswertung (Berliner Monat `monat=JJJJ-MM`) aus Data Insight."""
        month = request.query.get("monat") or datetime.date.today().strftime("%Y-%m")
        try:
            first = datetime.date.fromisoformat(f"{month}-01")
        except ValueError:
            return error_response("monat als JJJJ-MM erwartet.", 400)
        following = (first.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        try:
            summary = await self.sync.month_summary(first, following)
        except InsightError as exc:
            return error_response(str(exc), 503)
        return json_response({"monat": month, **summary}, 200)

    def build(self) -> web.Application:
        app = web.Application()
        app[APP_KEY] = self
        app.on_startup.append(self._on_startup)
        app.on_cleanup.append(self._on_cleanup)
        app.router.add_get("/", self.handle_index)
        app.router.add_get("/index.html", self.handle_index)
        app.router.add_get("/api/addon", self.handle_addon)
        app.router.add_get("/api/status", self.handle_status)
        app.router.add_get("/api/fahrzeuge", self.handle_vehicles)
        app.router.add_post("/api/fahrzeuge", self.handle_save_vehicle)
        app.router.add_put("/api/fahrzeuge/{vehicle_id}", self.handle_save_vehicle)
        app.router.add_get("/api/fahrzeuge/{vehicle_id}/einrichtung", self.handle_setup)
        app.router.add_get("/api/merkmale", self.handle_features)
        app.router.add_post("/api/merkmale", self.handle_save_feature)
        app.router.add_put("/api/merkmale/{feature_id}", self.handle_save_feature)
        app.router.add_get("/api/plaetze", self.handle_places)
        app.router.add_post("/api/plaetze", self.handle_assign_place)
        app.router.add_put("/api/plaetze/{platz}/ersatz", self.handle_place_fallback)
        app.router.add_get("/api/ladepunkte", self.handle_charge_points)
        app.router.add_put("/api/ladepunkte/{prefix}", self.handle_save_link)
        app.router.add_get("/api/vorgaenge", self.handle_sessions)
        app.router.add_put("/api/vorgaenge/{vorgang_id}", self.handle_correct_session)
        app.router.add_get("/api/auswertung", self.handle_summary)
        if (STATIC_DIR / "assets").is_dir():
            app.router.add_static("/assets", STATIC_DIR / "assets")
        return app


def helper_yaml(place: str) -> str:
    """HA-Helfer eines Fahrzeugplatzes zum Einfügen in configuration.yaml (Betreiber legt sie an)."""
    title = f"Fahrzeugplatz {place}"
    return f"""input_select:
  evms_{place}_ladeplan:
    name: "{title} Ladeplan"
    options: ["Überschuss", "Schnell"]
input_number:
  evms_{place}_prioritat:
    name: "{title} Priorität"
    min: 1
    max: 100
    step: 1
    mode: box
  evms_{place}_min_technisch_w:
    name: "{title} technisches Minimum"
    min: 0
    max: 22000
    step: 100
    unit_of_measurement: W
    mode: box
  evms_{place}_max_technisch_w:
    name: "{title} technisches Maximum"
    min: 0
    max: 22000
    step: 100
    unit_of_measurement: W
    mode: box
input_boolean:
  evms_{place}_freigabe:
    name: "{title} Ladefreigabe"
"""


def provider_connectors(attributes: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Anschlüsse des Providers aus `<a>_befehlsweg` (Vertrag EVMS–Provider 0.6)."""
    result = []
    for key, value in sorted((attributes or {}).items()):
        if key.endswith("_befehlsweg") and isinstance(value, str):
            connector = key[: -len("_befehlsweg")]
            result.append({"anschluss": connector, "befehlsweg": value,
                           "verbunden": (attributes or {}).get(f"{connector}_verbunden")})
    return result


def main() -> None:
    options = load_options()
    logging.basicConfig(level=getattr(logging, options["log_level"].upper(), logging.INFO),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    store = Store(DATA_DIR)
    if store.file_error:
        log.error("%s – Änderungen sind gesperrt, bis die Datei repariert ist.", store.file_error)
    web.run_app(EvmsApp(store, SupervisorClient(), options).build(), host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
