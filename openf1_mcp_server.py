# openf1_mcp_server.py
from typing import Any, Dict, List
from mcp.server.fastmcp import FastMCP
from api.openf1 import get_latest_race_positions

mcp = FastMCP("openf1-live-positions", json_response=True)


@mcp.tool()
async def get_latest_grand_prix_positions() -> List[Dict[str, Any]]:
    """
    Retrieve the most recent Formula 1 Grand Prix race results with no input parameters.

    This tool automatically:
      1. Identifies the latest Grand Prix race session by selecting the most recent
         session with session_type="Race".
      2. Fetches the up-to-date driver position data for that session.
      3. Enriches the results with driver information such as full name, three-letter code,
         team name, and team colour.
      4. Returns a structured list sorted by finishing position (P1, P2, P3, ...).

    Useful when you want to know the standings of the latest F1 race without providing
    any meeting_key or session_key.
    """
    return await get_latest_race_positions()


if __name__ == "__main__":
    mcp.run()