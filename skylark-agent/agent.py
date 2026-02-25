import os
import streamlit as st
import requests as http_requests
import json
from monday_client import fetch_board
from data_cleaner import clean_work_orders, clean_deals, get_data_quality_notes
from tools import (
    pipeline_summary, sector_performance,
    work_orders_summary, overdue_work_orders, leadership_update
)
from datetime import date

def get_board_ids():
    wo_id = os.environ.get("WORK_ORDERS_BOARD_ID") or st.secrets.get("WORK_ORDERS_BOARD_ID", "")
    deals_id = os.environ.get("DEALS_BOARD_ID") or st.secrets.get("DEALS_BOARD_ID", "")
    return wo_id, deals_id

@st.cache_data(ttl=300, show_spinner=False)
def load_data(wo_id: str, deals_id: str):
    wo_rows = fetch_board(wo_id)
    deals_rows = fetch_board(deals_id)
    wo_df = clean_work_orders(wo_rows)
    deals_df = clean_deals(deals_rows)
    return wo_df, deals_df

def call_gemini(prompt: str, api_key: str) -> str:
    """Call Gemini API directly via REST — works on all free tier accounts."""
    models_to_try = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-latest", 
        "gemini-pro",
        "gemini-1.0-pro"
    ]
    
    for model in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024}
        }
        try:
            resp = http_requests.post(url, json=payload, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            elif resp.status_code == 404:
                continue  # try next model
            else:
                return None
        except Exception:
            continue
    return None

def detect_intent(message: str) -> dict:
    msg = message.lower()
    intent = {"tool": None, "sector": None, "stage": None, "status": None, "quarter": None}

    for s in ["mining", "powerline", "energy", "solar", "agriculture", "infrastructure"]:
        if s in msg:
            intent["sector"] = s.title()
            break

    if "quarter" in msg or any(q in msg for q in ["q1","q2","q3","q4"]):
        intent["quarter"] = "current"

    if any(x in msg for x in ["leadership", "update", "briefing", "full report"]):
        intent["tool"] = "leadership_update"
    elif any(x in msg for x in ["overdue", "delayed", "late", "past due"]):
        intent["tool"] = "overdue"
    elif any(x in msg for x in ["work order", "execution", "operational", "ops", "project"]):
        intent["tool"] = "work_orders"
    elif any(x in msg for x in ["sector", "industry", "breakdown"]):
        intent["tool"] = "sector_performance"
    else:
        intent["tool"] = "pipeline"

    return intent

def execute_intent(intent, wo_df, deals_df) -> str:
    tool = intent["tool"]
    if tool == "leadership_update":
        return leadership_update(deals_df, wo_df)
    elif tool == "overdue":
        return overdue_work_orders(wo_df)
    elif tool == "work_orders":
        return work_orders_summary(wo_df, sector=intent["sector"], status=intent["status"])
    elif tool == "sector_performance":
        return sector_performance(deals_df)
    else:
        return pipeline_summary(deals_df, sector=intent["sector"], stage=intent["stage"], quarter=intent["quarter"])

def run_agent(user_message: str, history: list[dict]) -> str:
    wo_id, deals_id = get_board_ids()
    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")

    if not wo_id or not deals_id:
        return "⚠️ Board IDs not configured. Please check secrets.toml"

    try:
        wo_df, deals_df = load_data(wo_id, deals_id)
    except Exception as e:
        return f"⚠️ Failed to load Monday.com data: {str(e)}"

    quality_notes = ""
    if len(history) == 0:
        quality_notes = (
            get_data_quality_notes(wo_df, "Work Orders") + "\n" +
            get_data_quality_notes(deals_df, "Deals") + "\n\n"
        )

    try:
        intent = detect_intent(user_message)
        data_result = execute_intent(intent, wo_df, deals_df)
    except Exception as e:
        data_result = f"Error fetching data: {str(e)}"

    today = date.today().strftime("%B %d, %Y")
    prompt = f"""You are a BI assistant for Skylark Drones (India). Today is {today}. Currency: INR (₹).
Be concise and insightful. Note data gaps where relevant.

User asked: "{user_message}"

Data from Monday.com:
{data_result}

Answer clearly with business insight."""

    ai_response = call_gemini(prompt, api_key)

    if ai_response:
        return quality_notes + ai_response
    else:
        # Fallback: return clean raw data without AI
        return f"{quality_notes}{data_result}"
