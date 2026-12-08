"""Einzige Stelle mit Zugriff auf die Datenbank von Skytech Data Insight.

Vertrag `contract/contract_evms_data_insight/contract_evms_data_insight.md` (Version 0.8).
EVMS schreibt ausschließlich über die vier Funktionen `evms_*` mit der Rolle `skytech_evms`.
Das Passwort erscheint nie in Log, Ausnahme oder Status.
"""

from __future__ import annotations

import asyncio
import socket
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

CONTRACT_VERSION = "0.8"
DATABASE = "skytech"
ROLE = "skytech_evms"
CONNECT_TIMEOUT_S = 5
STATEMENT_TIMEOUT_MS = 20000
INVALID_INPUT_SQLSTATE = "22023"


class InsightError(RuntimeError):
    """Data Insight nicht nutzbar; Text für den Status."""


class InsightRejected(InsightError):
    """Ein Eintrag wurde fachlich abgelehnt (SQLSTATE 22023); Wiederholen hilft nicht."""


@dataclass(frozen=True)
class InsightSettings:
    host: str
    port: int
    password: str
    database: str = DATABASE


class InsightClient:
    def __init__(self, settings: InsightSettings) -> None:
        self.settings = settings
        self._conn: psycopg.AsyncConnection | None = None

    async def connect(self) -> None:
        if self._conn is not None and not self._conn.closed:
            return
        try:
            self._conn = await psycopg.AsyncConnection.connect(
                host=self.settings.host, hostaddr=await _ipv4(self.settings.host, self.settings.port),
                port=self.settings.port, dbname=self.settings.database, user=ROLE,
                password=self.settings.password, connect_timeout=CONNECT_TIMEOUT_S, autocommit=True,
                application_name="skytech_evms", options=f"-c statement_timeout={STATEMENT_TIMEOUT_MS}")
        except psycopg.OperationalError as exc:
            self._conn = None
            raise InsightError(_connect_reason(exc)) from None
        version = await self._fetchval("SELECT version FROM skytech.v_evms_vertrag")
        if version != CONTRACT_VERSION:
            await self.close()
            raise InsightError(f"Vertragsversion von Data Insight ist {version}, das EVMS erwartet {CONTRACT_VERSION}")

    async def close(self) -> None:
        if self._conn is not None:
            try:
                await self._conn.close()
            except Exception:  # noqa: BLE001 – Schließen darf nie werfen
                pass
        self._conn = None

    async def send(self, entry: dict[str, Any]) -> str:
        """Überträgt einen Postausgangseintrag; Ergebnis wie die Datenbankfunktion."""
        kind = entry["art"]
        if kind == "fahrzeug":
            return str(await self._fetchval("SELECT skytech.evms_fahrzeug_schreiben(%s, %s, %s)",
                                            (entry["id"], entry["revision"], Jsonb(entry["daten"]))))
        if kind == "merkmal":
            return str(await self._fetchval("SELECT skytech.evms_merkmal_schreiben(%s, %s, %s)",
                                            (entry["id"], entry["revision"], Jsonb(entry["daten"]))))
        if kind == "platz":
            daten = entry["daten"]
            await self._fetchval("SELECT skytech.evms_platz_zuordnen(%s, %s, %s::timestamptz)",
                                 (daten["platz"], daten["fahrzeug_id"], daten["gueltig_ab"]))
            return "ok"
        if kind == "vorgang":
            return str(await self._fetchval("SELECT skytech.evms_vorgang_schreiben(%s, %s, %s)",
                                            (entry["id"], entry["revision"], Jsonb(entry["daten"]))))
        raise InsightRejected(f"Unbekannte Art {kind!r}")

    async def month_summary(self, first_day: Any, next_month: Any) -> dict[str, list[dict[str, Any]]]:
        """Summen je Fahrzeug, Ladepunkt, Platz und Gastkennung für einen Berliner Monat
        aus `v_evms_vorgang_tag` (Vertrag 0.8)."""
        groups = {
            "fahrzeuge": "coalesce(fahrzeug_name, 'Gast')",
            "ladepunkte": "ladepunkt",
            "plaetze": "platz",
            "gaeste": "CASE WHEN fahrzeug_id IS NULL THEN coalesce(merkmal_id, '') END",
        }
        result: dict[str, list[dict[str, Any]]] = {}
        for key, expression in groups.items():
            rows = await self._fetch(
                f"SELECT {expression} AS gruppe, sum(energie_kwh), sum(pv_kwh), sum(speicher_kwh), sum(netz_kwh), "
                "sum(kosten_dynamisch_eur), sum(kosten_festpreis_eur), count(DISTINCT vorgang_id), "
                "bool_and(bestimmbar) "
                "FROM skytech.v_evms_vorgang_tag WHERE tag >= %s AND tag < %s "
                f"GROUP BY 1 HAVING {expression} IS NOT NULL ORDER BY 2 DESC",
                (first_day, next_month))
            result[key] = [{"gruppe": r[0], "energie_kwh": r[1], "pv_kwh": r[2], "speicher_kwh": r[3],
                            "netz_kwh": r[4], "kosten_dynamisch_eur": r[5], "kosten_festpreis_eur": r[6],
                            "vorgaenge": r[7], "bestimmbar": r[8]} for r in rows]
        return result

    async def _fetch(self, query: str, params: tuple = ()) -> list[tuple]:
        if self._conn is None:
            raise InsightError("Nicht verbunden")
        try:
            async with self._conn.cursor() as cursor:
                await cursor.execute(query, params)
                return await cursor.fetchall()
        except psycopg.Error as exc:
            await self.close()
            raise InsightError(_query_reason(exc)) from None

    async def _fetchval(self, query: str, params: tuple = ()) -> Any:
        if self._conn is None:
            raise InsightError("Nicht verbunden")
        try:
            async with self._conn.cursor() as cursor:
                await cursor.execute(query, params)
                row = await cursor.fetchone()
                return row[0] if row else None
        except psycopg.Error as exc:
            if exc.sqlstate == INVALID_INPUT_SQLSTATE:
                primary = getattr(getattr(exc, "diag", None), "message_primary", None) or "Eingabe ungültig"
                raise InsightRejected(f"Data Insight lehnt ab: {primary}") from None
            await self.close()
            raise InsightError(_query_reason(exc)) from None


def _connect_reason(exc: psycopg.OperationalError) -> str:
    text = str(exc)
    if "password authentication failed" in text:
        return "Anmeldung abgelehnt: Passwort für skytech_evms falsch"
    if "no pg_hba.conf entry" in text:
        return "Anmeldung abgelehnt: Verbindung nicht aus dem Add-on-Netz"
    if "does not exist" in text:
        return "Datenbank oder Benutzer skytech_evms fehlt – Data Insight zu alt?"
    return "Data Insight nicht erreichbar"


def _query_reason(exc: psycopg.Error) -> str:
    if isinstance(exc, psycopg.errors.InsufficientPrivilege):
        return "Data Insight verweigert den Zugriff – Vertragsversion prüfen"
    if isinstance(exc, psycopg.OperationalError):
        return "Verbindung zu Data Insight unterbrochen"
    return f"Datenbankfehler {exc.sqlstate or ''}".strip()


async def _ipv4(host: str, port: int) -> str | None:
    """IPv4-Adresse des Hosts: Data Insight lässt nur das IPv4-Add-on-Netz zu."""
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, family=socket.AF_INET,
                                                             type=socket.SOCK_STREAM)
    except OSError:
        return None
    return str(infos[0][4][0]) if infos else None
