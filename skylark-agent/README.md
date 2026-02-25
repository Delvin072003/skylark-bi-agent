# 🚁 Skylark Drones — BI Agent

An AI-powered business intelligence agent for Skylark Drones that answers founder-level queries by querying Monday.com boards live.

## Architecture

```
app.py              ← Streamlit chat UI
agent.py            ← Claude (claude-sonnet) + tool calling loop
monday_client.py    ← Monday.com GraphQL API client
data_cleaner.py     ← Data normalization (dates, numbers, sectors)
tools.py            ← BI analysis functions (pipeline, ops, overdue, leadership update)
```

**Flow:**
1. User types a question in chat
2. Claude decides which tools to call (pipeline, work orders, sector, etc.)
3. Tools fetch live data from Monday.com via GraphQL API
4. Data is cleaned and normalized
5. Claude synthesizes the result into a natural language answer

## Setup

### 1. Monday.com Setup
1. Import `Work_Order_Tracker_Data.csv` as a new board named **"Work Orders"**
   - Note: Skip the first blank row during import
2. Import `Deal_funnel_Data.csv` as a new board named **"Deals"**
3. Get your Board IDs from the URL: `monday.com/boards/BOARD_ID_HERE`
4. Get your API token: Profile → Developers → My Access Tokens

### 2. API Keys Needed
- **Monday.com API Token** — from your profile settings
- **Anthropic API Key** — from [console.anthropic.com](https://console.anthropic.com)

### 3. Local Setup
```bash
pip install -r requirements.txt

# Create .streamlit/secrets.toml and fill in your keys (see template)

streamlit run app.py
```

### 4. Deploy to Streamlit Cloud (free)
1. Push this folder to a GitHub repo
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo, set `app.py` as the entry point
4. Add secrets in the Streamlit Cloud dashboard (Settings → Secrets)

## Example Queries
- "How's our pipeline looking for the mining sector this quarter?"
- "Which deals are stalled in the proposal stage?"
- "How many work orders are overdue?"
- "Give me a sector breakdown of our deals"
- Click **"Generate Leadership Update"** for a full structured briefing

## Data Notes
- Currency is Indian Rupees (₹)
- Work Orders has 177 records, Deals has 347 records
- Some date and amount fields have missing values — the agent communicates this
- Sector names are normalized (e.g. "Power Line" → "Powerline")
