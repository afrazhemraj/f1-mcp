import os
import httpx
from typing import Any, Dict, List

OPENF1_BASE_URL = "https://api.openf1.org/v1"

def _get_headers() -> Dict[str, str]:
    return {"accept": "application/json"}

async def get_latest_race_session() -> Dict[str, Any]:
    """
    Find the most recent Grand Prix race session (session_type='Race').
    """
    params = {"session_type": "Race"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{OPENF1_BASE_URL}/sessions", params=params)
        resp.raise_for_status()
        sessions: List[Dict[str, Any]] = resp.json()

    if not sessions:
        raise RuntimeError("No race sessions found from OpenF1.")

    # sessions have date_start/date_end in ISO 8601; string max works for latest
    latest_race = max(sessions, key=lambda s: s["date_start"])
    print(f"Latest race session: {latest_race}")
    return latest_race


async def fetch_positions(
        meeting_key: str | None = None,
        session_key : str | None = None,
) -> List[Dict[str, Any]]:
    """
    Get the raw position data for any weekend/ session
    """
    params: Dict[str, str] = {}
    if meeting_key:
        params["meeting_key"] = meeting_key
    if session_key:
        params["session_key"] = session_key

    async with httpx.AsyncClient(timeout=10.0, headers=_get_headers()) as client:
        resp = await client.get(f"{OPENF1_BASE_URL}/position", params=params)
        resp.raise_for_status()
        return resp.json()

async def fetch_drivers(
    meeting_key: str | None = None,
    session_key: str | None = None,
) -> Dict[int, Dict[str, Any]]:
    """
    Fetch driver metadata for any weekend/ session and return a mapping:
        driver_number -> driver_info_dict
    """
    params: Dict[str, str] = {}
    if meeting_key:
        params["meeting_key"] = meeting_key
    if session_key:
        params["session_key"] = session_key

    async with httpx.AsyncClient(timeout=10.0, headers=_get_headers()) as client:
        resp = await client.get(f"{OPENF1_BASE_URL}/drivers", params=params)
        resp.raise_for_status()
        drivers = resp.json()

    by_number: Dict[int, Dict[str, Any]] = {}
    for d in drivers:
        dn = d["driver_number"]
        by_number[dn] = d
    return by_number

async def get_live_positions(
    meeting_key: str = "latest",
    session_key: str = "latest",
) -> List[Dict[str, Any]]:
    """
    Get the final position data for any weekend/ session and return a mapping with driver info.
    """
    raw_positions = await fetch_positions(meeting_key=meeting_key, session_key=session_key)
    drivers_by_number = await fetch_drivers(meeting_key=meeting_key, session_key=session_key)

    latest_by_driver: Dict[int, Dict[str, Any]] = {}
    for row in raw_positions:
        dn = row["driver_number"]
        prev = drivers_by_number.get(dn)

        row_date = row.get("date")
        prev_date = prev.get("date") if prev else None

        # If row has no date → skip it
        if row_date is None:
            continue

        # If previous had no date → accept row
        if prev_date is None or row_date > prev_date:
            latest_by_driver[dn] = row

    driver_position_data: List[Dict[str, Any]] = []
    for dn, pos in latest_by_driver.items():
        driver_metadata = drivers_by_number.get(dn)
        driver_position_data.append(
            {
                "position": pos["position"],
                "driver_number": dn,
                "driver_name": driver_metadata.get("full_name") or driver_metadata.get("broadcast_name"),
                "driver_code": driver_metadata.get("name_acronym"),
                "team_name": driver_metadata.get("team_name"),
                "team_colour": driver_metadata.get("team_colour"),
                "gap_to_leader": pos.get("gap_to_leader"),
                "interval": pos.get("interval"),
                "meeting_key": pos.get("meeting_key"),
                "session_key": pos.get("session_key"),
                "last_update": pos.get("date"),
            }
        )

    driver_position_data.sort(key=lambda x: x["position"])
    return driver_position_data

async def get_latest_race_positions() -> List[Dict[str, Any]]:
    """
    Get the latest RACE ONLY position data with driver mappings.
    """
    latest_race = await get_latest_race_session()
    return await get_live_positions(
        meeting_key=str(latest_race["meeting_key"]),
        session_key=str(latest_race["session_key"]),
    )
