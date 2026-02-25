import requests
import os
import streamlit as st

MONDAY_API_URL = "https://api.monday.com/v2"

def get_headers():
    token = os.environ.get("MONDAY_API_KEY") or st.secrets.get("MONDAY_API_KEY", "")
    return {
        "Authorization": token,
        "Content-Type": "application/json",
        "API-Version": "2024-01"
    }

def query_monday(graphql_query: str) -> dict:
    try:
        response = requests.post(
            MONDAY_API_URL,
            json={"query": graphql_query},
            headers=get_headers(),
            timeout=15
        )
        response.raise_for_status()
        data = response.json()
        if "errors" in data:
            return {"error": str(data["errors"])}
        return data
    except Exception as e:
        return {"error": str(e)}

def get_board_columns(board_id: str) -> dict:
    """Returns a dict of {column_id: column_title}"""
    query = """
    query {
      boards(ids: %s) {
        columns {
          id
          title
        }
      }
    }
    """ % board_id
    result = query_monday(query)
    try:
        cols = result["data"]["boards"][0]["columns"]
        return {c["id"]: c["title"] for c in cols}
    except Exception:
        return {}

def fetch_board(board_id: str) -> list[dict]:
    """Fetch all items and return rows with human-readable column names."""
    if not board_id:
        return []

    # First get column title mapping
    col_map = get_board_columns(board_id)

    query = """
    query {
      boards(ids: %s) {
        name
        items_page(limit: 500) {
          items {
            id
            name
            column_values {
              id
              text
            }
          }
        }
      }
    }
    """ % board_id

    result = query_monday(query)
    if "error" in result:
        return []

    try:
        items = result["data"]["boards"][0]["items_page"]["items"]
        rows = []
        for item in items:
            # Use item name as the primary name field
            row = {"_name": item["name"], "_id": item["id"]}
            for col in item["column_values"]:
                # Map column ID to human-readable title
                col_title = col_map.get(col["id"], col["id"])
                row[col_title] = col["text"] or ""
            rows.append(row)
        return rows
    except Exception:
        return []
