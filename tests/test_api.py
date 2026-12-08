"""HTTP-Schnittstelle des Add-ons (ohne Supervisor, ohne Data Insight)."""

import asyncio

from aiohttp.test_utils import TestClient, TestServer

import main
from store import Store
from supervisor_client import SupervisorClient, evms_charge_points


def _run(tmp_path, scenario):
    async def run():
        app = main.EvmsApp(Store(tmp_path), SupervisorClient(token=""), main.load_options(tmp_path / "fehlt.json"))
        app._on_startup = _noop  # kein Hintergrundabgleich im Test
        client = TestClient(TestServer(app.build()))
        await client.start_server()
        try:
            await scenario(client)
        finally:
            await client.close()
    asyncio.run(run())


async def _noop(_app):
    return None


def test_fahrzeug_merkmal_platz_ueber_api(tmp_path):
    async def scenario(client):
        response = await client.post("/api/fahrzeuge", json={"name": "VW ID7", "kapazitaet_kwh": 77})
        assert response.status == 201
        vw = await response.json()
        response = await client.put(f"/api/fahrzeuge/{vw['fahrzeug_id']}", json={"name": ""})
        assert response.status == 422 and "name" in (await response.json())["field_errors"]
        assert (await client.put("/api/fahrzeuge/f_x", json={"name": "x"})).status == 404
        response = await client.post("/api/merkmale", json={"art": "rfid", "name": "Chip", "kennung": "AA11"})
        assert response.status == 201 and "kennung" not in await response.json()
        assert (await client.post("/api/plaetze", json={"platz": "fahrzeug1",
                                                        "fahrzeug_id": vw["fahrzeug_id"]})).status == 201
        status = await (await client.get("/api/status")).json()
        assert status["anzahl"] == {"fahrzeuge": 1, "merkmale": 1, "plaetze": 1}
        assert status["postausgang"]["eintraege"] == 3 and status["insight"]["konfiguriert"] is False
        assert (await (await client.get("/api/addon")).json())["config_path"] is None
        ladepunkte = await (await client.get("/api/ladepunkte")).json()
        assert ladepunkte == {"ladepunkte": [], "hems_erreichbar": False, "anschluesse": [],
                              "provider_erreichbar": False}
        response = await client.put("/api/ladepunkte/wallbox", json={"anschluss": "goe_garage"})
        assert response.status == 200
        ladepunkte = await (await client.get("/api/ladepunkte")).json()
        assert ladepunkte["ladepunkte"][0]["anschluss"] == "goe_garage"
        assert ladepunkte["ladepunkte"][0]["im_hems"] is False
        response = await client.put("/api/plaetze/fahrzeug1/ersatz", json={"ladeplan": "schnell", "prioritat": 2.5})
        assert response.status == 422 and "prioritat" in (await response.json())["field_errors"]
        response = await client.put("/api/plaetze/fahrzeug1/ersatz",
                                    json={"ladeplan": "schnell", "prioritat": 2, "max_technisch_w": 7400})
        assert response.status == 200
        plaetze = (await (await client.get("/api/plaetze")).json())["plaetze"]
        assert plaetze[0]["ersatz"]["max_technisch_w"] == 7400
        assert (await (await client.get("/api/vorgaenge")).json()) == {"vorgaenge": []}
        setup = await (await client.get(f"/api/fahrzeuge/{vw['fahrzeug_id']}/einrichtung")).json()
        assert setup["platz"] == "fahrzeug1" and setup["merkmale"] == 0
        assert setup["helfer"]["freigabe"] is None  # ohne Supervisor unbekannt
        assert "evms_fahrzeug1_freigabe:" in setup["yaml"] and setup["ersatz"]["max_technisch_w"] == 7400
        assert (await client.get("/api/fahrzeuge/f_x/einrichtung")).status == 404
        assert (await client.put("/api/vorgaenge/v_x", json={"korrektur_grund": "x"})).status == 404
    _run(tmp_path, scenario)


def test_ladepunkte_nur_mit_anbindung_evms():
    attrs = {"ladeziele": {"garage": {"anbindung": "evms", "ladeplan": "schnell", "profil": "fahrzeug",
                                      "zugang": "frei", "leistung_w": 11000, "grund": None},
                           "carport": {"anbindung": "wallbox_provider"}}}
    assert [p["prefix"] for p in evms_charge_points(attrs)] == ["garage"]
    assert evms_charge_points(None) == [] and evms_charge_points({"ladeziele": []}) == []


def test_auswertung_monat_und_fehler(tmp_path):
    async def scenario(client):
        app = client.server.app[main.APP_KEY]
        calls = []

        async def summary(first, following):
            calls.append((first.isoformat(), following.isoformat()))
            return {"fahrzeuge": [{"gruppe": "VW", "energie_kwh": 12.5}], "ladepunkte": [], "plaetze": [], "gaeste": []}

        app.sync.month_summary = summary
        body = await (await client.get("/api/auswertung?monat=2026-12")).json()
        assert body["monat"] == "2026-12" and body["fahrzeuge"][0]["energie_kwh"] == 12.5
        assert calls == [("2026-12-01", "2027-01-01")]
        assert (await client.get("/api/auswertung?monat=12.2026")).status == 400

        async def broken(first, following):
            from insight_client import InsightError
            raise InsightError("Data Insight nicht erreichbar")

        app.sync.month_summary = broken
        response = await client.get("/api/auswertung?monat=2026-11")
        assert response.status == 503 and "nicht erreichbar" in (await response.json())["error"]
    _run(tmp_path, scenario)
