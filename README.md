# CrisisPilot



AI-Powered Supply Chain Crisis Intelligence Platform

## Overview

CrisisPilot is an AI-driven operational intelligence platform designed to help enterprises, logistics operators, and government organizations understand, assess, and respond to global disruption events.

The system continuously ingests live news feeds, identifies potential supply chain disruptions, evaluates operational risks, and recommends actionable response strategies.

Unlike traditional news monitoring tools, CrisisPilot focuses on operational decision support rather than information aggregation.

## Setup and Running (Windows)

### Requirements

- Node.js LTS and npm
- Python 3.12 or later
- Docker Desktop (for MongoDB and Elasticsearch), or accessible installations of these services
- A Gemini API key (for AI analysis and simulation requests)

### 1. Start MongoDB and Elasticsearch

With Docker Desktop running, execute these commands once in PowerShell:

```powershell
docker run -d --name crisispilot-mongo -p 27017:27017 mongo:7
docker run -d --name crisispilot-es -p 9200:9200 -e "discovery.type=single-node" -e "xpack.security.enabled=false" docker.elastic.co/elasticsearch/elasticsearch:8.15.0
```

On subsequent runs, start the existing containers with:

```powershell
docker start crisispilot-mongo crisispilot-es
```

### 2. Set up and start the backend

In a new PowerShell terminal:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt pymongo "elasticsearch<9"
```

Create `backend/.env` and enter your Gemini API key:

```dotenv
GEMINI_API_KEY=buraya_gemini_api_anahtariniz
MONGODB_URI=mongodb://localhost:27017
```

Then, still from the `backend` directory, start the API:

```powershell
uvicorn app.main:app --reload --port 8000
```

Elasticsearch must be reachable for the backend to start. `GEMINI_API_KEY` is required for analysis and simulation requests. If you use MongoDB Atlas, replace `MONGODB_URI` with your Atlas connection string.

### 3. Create your account

Nobody can use the system without signing in, and there is no page to register on. In a third PowerShell terminal, create an account and choose its password:

```powershell
cd backend
.\.venv\Scripts\python.exe -m scripts.add_user
```

The account is saved in the MongoDB database that `backend/.env` points to. Each person who runs CrisisPilot with a database on their own computer runs the command there. This account does not work in the demo below, which has a database and an account of its own: there the sign-in page says that the username or the password is wrong.

The same command gives an existing account a new password. Decisions, reviews, route changes and saved scenarios are recorded with the name of the account. Only a hash of the password is stored (scrypt). A session ends after seven days or when the person signs out.

### 4. Set up and start the frontend

In another PowerShell terminal:

```powershell
cd frontend
npm ci
npm run dev
```

The app is available at `http://localhost:3000`. Vite proxies `/api` requests to the backend at `http://localhost:8000`. The backend health check is at `http://localhost:8000/`, and the API documentation is at `http://localhost:8000/docs`.

The frontend does not require a `.env.local` file. Do not put secrets in the frontend; Git ignores `backend/.env`.

### Try it with invented events

`scripts/demo.py` starts the backend with example events in a database of its own, so that the real data stays untouched. It has an account of its own, which it prints when it starts. Run it from `backend` in place of the normal backend:

```powershell
.\.venv\Scripts\python.exe -m scripts.demo
```

[docs/DENEME_REHBERI.md](docs/DENEME_REHBERI.md) (in Turkish) lists what to try, what to expect, and how the features were tested.

---

# Problem

Global supply chains are increasingly exposed to:

* Geopolitical conflicts
* Port closures
* Maritime disruptions
* Extreme weather events
* Trade restrictions
* Energy crises
* Transportation bottlenecks

Decision makers often receive fragmented information from multiple sources and lack a centralized system capable of translating events into operational actions.

CrisisPilot addresses this challenge by transforming raw disruption events into actionable intelligence.

---

# Key Features

## Live Event Monitoring

Continuously ingests global disruption news from RSS sources.

Examples:

* Geopolitical conflicts
* Port congestion
* Maritime incidents
* Trade sanctions
* Transportation disruptions

---

## AI Crisis Analysis

Each disruption event is analyzed using Gemini AI.

Generated insights include:

* Crisis severity
* Executive summary
* Recommended response strategy
* Supply chain impact
* Risk assessment
* Alternative logistics hubs
* Priority actions

---

## Historical Similarity Search

Before generating recommendations, CrisisPilot retrieves historically similar disruption events.

This improves:

* Recommendation quality
* Decision consistency
* Context awareness

---

## Impact Analysis

Shows what happens if a person marks passages as closed. When opened from an event, the passages near it are preselected.

* How many connections between the 50 busiest container ports lose their usual route, how many are left without any sea route, and the extra sailing time
* Which passages and capes the routes move to, and which ports are affected most
* Which tracked shipments still have a closed passage ahead

A closure can be saved as a scenario, with a name, a note and the figures of that moment. Saved scenarios are listed next to each other to compare them, and an opened one can be calculated again with the shipments of today. They are not changed or deleted by the application.

The figures come from the shortest path algorithm of the Route Planner, not from an AI model, and match the case study below. Every port pair counts the same, so they show how far a closure reaches, not how much trade it affects. Ship size, canal capacity, port time and cost are not considered.

---

## Response Planning

Generates operational recommendations including:

* Alternative routing strategies
* Mitigation actions
* Resource prioritization
* Risk reduction approaches

They are shown with each event on the Live Events page, where the decision is also recorded.

---

## Route Planning

Calculates alternative sea routes when a passage such as the Suez Canal is closed. Passages near an event are preselected, and the user decides which ones are closed. When the plan starts from an event, each route that comes within 300 km of it says so, also if no closed passage lies on it.

Routes come from a shortest path algorithm, not from an AI model. The network and ports are from the [searoute](https://github.com/genthalili/searoute-py) package (Oak Ridge National Laboratory and Eurostat shipping lanes, UN/LOCODE ports). Results cover distance and sailing time only and are not for navigation.

A person can mark the ship as too large for the Panama Canal: longer than 370.33 m or wider than 51.25 m ([Panama Canal Authority, OP Notice to Shipping N-1-2025](https://pancanal.com/wp-content/uploads/2021/08/N01-2025-Vessel-Requirements.pdf)). Then no route uses the canal, neither the usual one nor an alternative, also when the route of the tracked shipment is changed later. The option is off by default. The draft limit is not checked, because the canal changes it with the water level of Gatun Lake. The Assistant, the Impact Analysis and the case study below do not consider the size of ships.

### Observed ship traffic

The Route Planner and the Shipments page show how many ships a day really pass through each passage, compared with a normal year and with the same week a year ago. A headline says that something happened; the traffic shows whether ships stopped coming. It only informs: no passage is marked as closed because of it.

- **Source:** daily transit estimates from [IMF PortWatch](https://portwatch.imf.org) ("Sources: Kpler; UN Global Platform; IMF PortWatch"), requested through its public API and kept for 12 hours. Later requests renew it in the background. The last answer is also saved in `backend/.cache`, so that it is still there after a restart. If it is more than a day old, the page says when it was received. No key is needed. The data is updated weekly. For commercial redistribution, PortWatch asks to be contacted.
- **Normal:** the average from November 2022 to October 2023, the last twelve full months before the Red Sea attacks. A drop of 30% or more is highlighted. No week at Gibraltar, Malacca or Sunda reached that from November 2023 to December 2026.
- **Limits:** the counts come from ship signals (AIS). Ships that switch them off are missing, and PortWatch reports jamming and dark ships in the Strait of Hormuz in 2026. There is no data for the Dardanelles. If PortWatch cannot be reached, routes still work.

---

## Shipment Tracking and Alerts

A route from the Route Planner can be tracked as a shipment. Its position is estimated from the departure time and the speed. It is not a report from the ship, because no live ship data is connected.

An alert appears when an event analyzed in the last 30 days lies within 300 km of the rest of the route. This is a distance calculation, not an AI decision, but the location of an event comes from the AI analysis and is approximate. A person either keeps the route or chooses a new one that starts at the estimated position. Both are recorded with a reason and a name. Do not enter confidential shipment details.

### Effect on the destination

A shipment can have two optional dates: when the delivery is needed, and how long the stock at the destination lasts. Both can be changed later, for example after a new stock count. The Shipments page then shows whether the ship arrives in time and for how many days the stock is used up: on the current route, for the shortest way around if the passages near the alerts were closed, and for each route that a person compares. The delay always refers to the first plan.

These are date comparisons, not AI estimates. The arrival is sailing time only, so port time and transport inland come on top. Do not enter real stock levels of an organization that are not public.

---

## Assistant

Answers questions in plain language, also in Turkish: "From Mersin to Singapore with the Suez Canal closed", "Do my shipments have alerts?", "Which events are most critical?". The AI model only reads the message and fills in a query: origin, destination, closed passages and speed. Code looks up the ports and calculates every figure, and the answer shows what was understood. A closure that the route network does not know, such as the Black Sea, is named as not taken into account. Events are not filtered by place, and the answer says so. When several ports have the same name, the person chooses.

The assistant changes nothing. The model receives the message and the previous query, but no shipments and no stored events. Messages go to the AI service, so do not write confidential information.

### Case study: planner against real crises

`backend/scripts/case_study.py` closes a passage for all pairs of the 50 busiest container ports and puts the proposed routes next to the ship traffic that PortWatch observed: the Red Sea attacks (January and February 2024) and the closure of the Strait of Hormuz (March to May 2026), each against the same months a year earlier.

```powershell
.\.venv\Scripts\python.exe -m scripts.case_study
```

The comparison shows whether the direction is right, not the amount: every pair of ports counts the same, and the traffic has other causes too, such as the drought at the Panama Canal in 2023 and 2024. The planner does not know such limits, and the case study leaves the option for large ships off. For part of the routes between East Asia and Europe it therefore proposes the Panama Canal first, unless a person marks it as closed.

---

## Decision Log

A person chooses one of the three courses of action, or describes another action, and gives a reason. The name comes from the account that is signed in. Each decision is added to a log that is never changed: a new decision becomes the current one and the earlier one stays. The log keeps whether the AI recommendation was followed, the model and the grounding rate of the analysis. Entries from before the accounts keep the name that was typed then.

## Incident Report Draft

From an analyzed event, a person can open a draft with the fields of the [incident reporting form](https://shipping.nato.int/nsc/incident-reporting.aspx) of the NATO Shipping Centre. Only the description is filled in, with the text and the source of the news report. The other fields ask for first-hand facts about a ship, so they stay empty and are marked instead of being guessed. Assessments of the AI model are left out.

CrisisPilot does not send the report and does not store what is typed. The person copies it, checks it and sends it, only for a real incident. How reports are sent has to be decided when the system goes live.

## Evaluation

`backend/scripts/run_evaluation.py` analyzes each historical event from its first-day description under three conditions: no past events (`llm_only`), past events found by keyword search (`keyword`), and by semantic search (`semantic`). The tested event is never given as a past event (leave-one-out). Results go to `backend/eval_results/`: one row per analysis, the full analyses for scoring by people, and averages per condition.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_evaluation --repeats 3 --checked-only
```

Only report results on events checked by a second person. A full run needs events × 3 conditions × repeats analyses. With EVREN (`LLM_PROVIDER=evren`) one analysis takes about two minutes, so start long runs in the evening, when credits also cost half. The Gemini free tier (20 requests a day per model) is too small for a full run. The script stops after 3 failures in a row.

### Rating the proposed courses of action

Two people score how well the proposed courses of action match what was actually done (0, 1 or 2), without knowing which condition produced them. `scripts/rate_plans.py` writes the sheets from a finished run and, once both are filled in, computes the mean score per condition and the agreement between the raters (Cohen's kappa):

```powershell
.\.venv\Scripts\python.exe -m scripts.rate_plans export eval_results\<time>
.\.venv\Scripts\python.exe -m scripts.rate_plans score eval_results\<time>
```

`export` rates repeat 1 by default and writes `eval_results/<time>/rating/`: one sheet per rater (`sheet_rater_A.csv`, `sheet_rater_B.csv`, the same items in a random order), `RUBRIC.txt`, and `key.csv`, which links each item to its condition and must not be given to the raters. Identifiers of past events are replaced by `[past event]` in the sheets. The sheets open in Excel; save them as CSV with the same name. `score` writes `rating/summary.csv`.

## Future Work: Quantum Optimization

Not implemented. A possible experiment is to assign many shipments to routes with limited capacity and compare a quantum algorithm with a classical solver.

---

# System Architecture

```text
                ┌─────────────────┐
                │   RSS Sources   │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ News Ingestion  │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ MongoDB Storage │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Elasticsearch   │
                │ Similar Search  │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Gemini Analysis │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Analysis Result │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ FastAPI Backend │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ React Frontend  │
                └─────────────────┘
```

---

# Tech Stack

## Frontend

* React
* TypeScript
* Vite
* TanStack Query
* TailwindCSS

---

## Backend

* FastAPI
* Python

---

## Databases

### MongoDB

Stores:

* Events
* AI analyses
* Historical records

### Elasticsearch

Provides:

* Similar event retrieval
* Historical matching
* Semantic search

---

## AI Layer

### Gemini 3.8 Flash

The model is `gemini-3.8-flash` (stable, no shutdown date announced in December 2026). Set `GEMINI_MODEL` in `backend/.env` to use another one. Google routes a retired model to its replacement without an error: `gemini-2.5-flash` has been answered by `gemini-3.5-flash-lite` since 1 December 2026. Check the [deprecations page](https://ai.google.dev/gemini-api/docs/deprecations) before changing the model or reporting results.

### EVREN (optional)

Analyses can instead be written by an open-weight model on [EVREN](https://evren.ssyz.org.tr), the AI platform of the Presidency of Defence Industries (SSB). Sign in with e-Devlet, create an API key of class "LLM Çıkarım", and add to `backend/.env`:

```dotenv
LLM_PROVIDER=evren
EVREN_API_KEY=your_evren_key
EVREN_MODEL=gemma-4-31b
```

`EVREN_BASE_URL` defaults to `https://evren-llmapi.ssyz.org.tr/v1`. Thinking mode is requested explicitly with each call (`EVREN_THINKING`, default `true`), so the switch on the key page does not change results; the recorded model name then reads `gemma-4-31b (thinking)`. Busy-queue errors (429, 5xx) and failed connections are retried twice, after 15 and 60 seconds. An answer that times out (after 5 minutes) is not requested again, because the platform may still be writing it and would charge twice. Name a model rather than `auto`, so that results can be reproduced. Each analysis records the model that wrote it. Usage is paid in platform credits, which cost twice as much on weekdays between 09:00 and 18:00 (Turkish time), so run long evaluations outside those hours. Prompts are logged by the platform, and its terms let it use what is created on it, so send only public information. Embeddings still come from Gemini.

### Embeddings

Embeddings use `gemini-embedding-001` (shutdown date 14 May 2028). Changing the embedding model means indexing all events again, because vectors from different models cannot be compared.

Used for:

* Crisis classification
* Impact estimation
* Strategy generation
* Risk assessment

---

# Data Flow

## Step 1

RSS feeds are periodically fetched.

```text
RSS Feed
    ↓
News Event
```

---

## Step 2

Event is stored in MongoDB.

```text
News Event
    ↓
MongoDB
```

---

## Step 3

Event is indexed in Elasticsearch.

```text
MongoDB
    ↓
Elasticsearch
```

---

## Step 4

Historical similar events are retrieved.

```text
Current Event
      +
Historical Matches
```

---

## Step 5

Gemini generates operational analysis.

```text
Event
 +
Historical Context
      ↓
Gemini
      ↓
Analysis
```

---

## Step 6

Frontend consumes analysis through FastAPI.

```text
Analysis
    ↓
REST API
    ↓
Dashboard
```

---

# Database Schema

## Event

```json
{
  "_id": "...",

  "event_text": "...",

  "response": {
    "crisis_level": "...",

    "executive_summary": "...",

    "recommended_strategy": {
      "name": "...",
      "reason": "..."
    },

    "expected_outcome": {
      "delay_reduction_percent": 0,
      "cost_saving_percent": 0,
      "risk_reduction_percent": 0
    },

    "top_actions": [],

    "supply_chain_impact": {
      "delay_days": 0,
      "cost_increase_percent": 0
    },

    "recommended_hubs": [],

    "secondary_risks": [],

    "confidence_score": 0
  },

  "created_at": "..."
}
```

---

# API Endpoints

## Events

```http
GET /events
```

Returns all analyzed events.

---

## Event Detail

```http
GET /events/{id}
```

Returns detailed event information.

---

## Search

```http
GET /events/search?q=
```

Searches stored events.

---

## Ingestion

```http
GET /analysis/ingest
```

Triggers RSS ingestion pipeline.

---

# Reliability Strategy

Gemini failures are handled through fallback responses.

If Gemini becomes unavailable:

```text
Gemini Failure
      ↓
Fallback Strategy
      ↓
Application Continues
```

This prevents platform downtime during API outages.

---

# Team

CrisisPilot was developed as an intelligent crisis response platform focused on operational resilience, supply chain continuity, and AI-assisted decision making.


