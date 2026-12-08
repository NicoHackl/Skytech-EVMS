"""EVMS gegen eine von Data Insight migrierte Datenbank (Migration 0008).

Läuft nur mit `EVMS_INSIGHT_TEST_DSN` (Superuser-DSN auf die Datenbank `skytech_test`,
die die Integrationstests von Skytech-Data-Insight anlegen).
"""

import asyncio
import os
from urllib.parse import urlparse

import pytest

from insight_client import InsightClient, InsightSettings
from store import Store
from sync import InsightSync

DSN = os.environ.get("EVMS_INSIGHT_TEST_DSN")


@pytest.mark.skipif(not DSN, reason="EVMS_INSIGHT_TEST_DSN nicht gesetzt – keine Data-Insight-Datenbank")
def test_abgleich_gegen_data_insight(tmp_path):
    import psycopg

    url = urlparse(DSN)
    password = "evms-integration-123"

    async def run():
        admin = await psycopg.AsyncConnection.connect(DSN, autocommit=True)
        await admin.execute(f"ALTER ROLE skytech_evms LOGIN PASSWORD '{password}'")
        await admin.execute("TRUNCATE skytech.evms_vorgang_tag, skytech.evms_vorgang_revision, skytech.evms_vorgang, "
                            "skytech.evms_platz_zuordnung, skytech.evms_merkmal, skytech.evms_fahrzeug")

        async def host():
            return url.hostname

        store = Store(tmp_path)
        vw = store.save_vehicle(None, {"name": "VW ID7", "kapazitaet_kwh": 77, "farbe": "#18bcf2"})["fahrzeug_id"]
        store.save_feature(None, {"art": "rfid", "name": "Chip Nico", "fahrzeug_id": vw, "kennung": "04A1B2C3"})
        store.assign_place({"platz": "fahrzeug1", "fahrzeug_id": vw})
        store.save_vehicle(vw, {"name": "VW ID7 Nico", "kapazitaet_kwh": 77})

        sync = InsightSync(store, password, url.port, host, client_factory=lambda settings: InsightClient(
            InsightSettings(settings.host, settings.port, settings.password, database=url.path.lstrip("/"))))
        status = await sync.tick()
        assert status["verbunden"] and status["grund"] is None, status
        assert store.outbox() == []
        row = await (await admin.execute("SELECT name, kapazitaet_kwh, farbe, revision FROM skytech.evms_fahrzeug")
                     ).fetchone()
        assert row == ("VW ID7 Nico", 77.0, None, 2)
        merkmal = await (await admin.execute("SELECT art, name, fahrzeug_id FROM skytech.evms_merkmal")).fetchone()
        assert merkmal == ("rfid", "Chip Nico", vw)
        # Die rohe Kennung erreicht Data Insight nie.
        dump = await (await admin.execute("SELECT string_agg(t::text, ' ') FROM skytech.evms_merkmal t")).fetchone()
        assert "04A1B2C3" not in dump[0]
        assert (await (await admin.execute("SELECT platz, fahrzeug_id FROM skytech.evms_platz_zuordnung")).fetchone()
                ) == ("fahrzeug1", vw)
        # Wiederholung derselben Revision ändert nichts (idempotent).
        store.save_vehicle(vw, {"name": "VW ID7 Nico", "kapazitaet_kwh": 77})
        await sync.tick()
        # Monatsauswertung: die Abfrage läuft gegen die echten Sichten (noch ohne Vorgänge leer).
        from datetime import date
        summary = await sync.month_summary(date(2026, 12, 1), date(2027, 1, 1))
        assert summary == {"fahrzeuge": [], "ladepunkte": [], "plaetze": [], "gaeste": []}
        # Vorgang (P5b): Gast, später erkannt, dann abgesteckt – drei Revisionen.
        store.start_session("goe_garage", "wallbox", "pz1")
        store.update_session("goe_garage", zulassung="gast")
        store.update_session("goe_garage", fahrzeug_id=vw, erkannt_ab="2026-12-08T10:10:00+00:00")
        ended = store.end_session("goe_garage")
        await sync.tick()
        assert store.outbox() == [] and sync.status.verworfen == []
        row = await (await admin.execute(
            "SELECT ladepunkt, zulassung, fahrzeug_id, revision, ende IS NOT NULL FROM skytech.evms_vorgang "
            "WHERE vorgang_id = %s", (ended["vorgang_id"],))).fetchone()
        assert row == ("wallbox", "gast", vw, 3, True)
        await sync.close()
        await admin.close()

    asyncio.run(run())
