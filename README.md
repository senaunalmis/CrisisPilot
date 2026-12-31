# CrisisPilot

Decision support for supply chain crises. CrisisPilot follows the news, analyzes disruptions with cited evidence, calculates sea routes around closed passages, and shows which shipments are affected. A person makes every decision, and each one is recorded with a reason and a name.

## Features

| Page | What it does |
|---|---|
| Dashboard | Key figures, a map of the events and the regions with the highest risk |
| Live Events | News items, their analysis with sources, three courses of action, the decision, and an incident report draft |
| Route Planner | Sea routes when passages such as the Suez Canal are closed, with the ship traffic observed in each passage |
| Shipments | Estimated position of tracked shipments, alerts for events near the route, and the effect on the destination |
| Impact Analysis | What a closure does to the connections between the 50 busiest container ports; saved scenarios to compare |
| Assistant | Questions about routes, shipments and events in plain language |
| Decision Log | Every recorded decision; entries are never changed |

Routes, distances, alerts and delays are calculated by code, not by an AI model. [docs/METHODS.md](docs/METHODS.md) explains the calculations, data sources and limits, the evaluation and the case study.

## Installation (Windows)

You need [Node.js LTS](https://nodejs.org), Python 3.12 or later, [Docker Desktop](https://www.docker.com/products/docker-desktop/) and a [Gemini API key](https://aistudio.google.com/apikey). All commands start in the project directory.

### 1. Databases

```powershell
docker run -d --name crisispilot-mongo -p 127.0.0.1:27017:27017 -v crisispilot-mongo:/data/db mongo:7
```

```powershell
docker run -d --name crisispilot-es -p 127.0.0.1:9200:9200 -v crisispilot-es:/usr/share/elasticsearch/data -e "discovery.type=single-node" -e "xpack.security.enabled=false" docker.elastic.co/elasticsearch/elasticsearch:8.15.0
```

Keep `127.0.0.1` in both commands. The databases have no password, and without it every computer in the same network can open them.

### 2. Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Enter your Gemini API key in `backend/.env`. Then load the past events that analyses are compared with:

```powershell
.\.venv\Scripts\python.exe -m scripts.load_historical_events
```

### 3. Your account

There is no page to register on. This command creates an account, or gives an existing one a new password:

```powershell
.\.venv\Scripts\python.exe -m scripts.add_user
```

The account is saved in the database that `backend/.env` points to. Everybody who runs CrisisPilot with a database of their own creates their account there.

### 4. Frontend

```powershell
cd frontend
npm ci
```

## Running

Start the databases, the backend and the frontend, the last two in a terminal of their own:

```powershell
docker start crisispilot-mongo crisispilot-es
```

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm run dev
```

Open `http://localhost:3000`.

### Demo with invented events

```powershell
cd backend
.\.venv\Scripts\python.exe -m scripts.demo
```

Run it in place of the backend. The demo has a database and an account of its own, which it prints when it starts, and it begins from the same state each time. Your own account does not work in it. [docs/DENEME_REHBERI.md](docs/DENEME_REHBERI.md) (in Turkish) lists what to try and what to expect.

## Settings

`backend/.env` holds the settings. Git ignores the file. Restart the backend after a change.

| Name | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | | Required for analyses, the news filter, the assistant and embeddings |
| `GEMINI_MODEL` | `gemini-3.8-flash` | A fixed model, so that results can be reproduced |
| `LLM_PROVIDER` | `gemini` | `gemini` or `evren` ([details](docs/METHODS.md#ai-models)) |
| `EVREN_API_KEY` | | Required with `LLM_PROVIDER=evren` |
| `EVREN_MODEL` | `gemma-4-31b` | Model on EVREN |
| `EVREN_BASE_URL` | `https://evren-llmapi.ssyz.org.tr/v1` | Address of EVREN |
| `EVREN_THINKING` | `true` | Asks EVREN for thinking mode |
| `MONGODB_URI` | `mongodb://localhost:27017` | Address of MongoDB |
| `MONGODB_DATABASE` | `crisispilot` | Name of the database |
| `ELASTICSEARCH_URL` | `http://localhost:9200` | Address of Elasticsearch |
| `EVENTS_INDEX` | `events` | Search index of the analyzed events |
| `NEWS_POLL_MINUTES` | `15` | Minutes between news checks; `0` turns them off |
| `SECURE_COOKIES` | `false` | `true` as soon as the system is reached over https |
| `API_DOCS` | `false` | `true` opens the API description at `http://localhost:8000/docs` |

## Security

- Every API address except sign-in needs a session. Sessions end after seven days or at sign-out.
- Passwords are stored as scrypt hashes, and session tokens as hashes too. The cookie cannot be read by scripts and is not sent from other sites.
- Sign-in allows 5 attempts a minute for an account and 30 for an address. Each account can use the AI model 30 times in 10 minutes. The counts are kept in memory, so run one backend process.
- Requests over 1 MB and overlong values are refused.
- The API description is off by default, and the backend sends security headers with every answer.

**This setup is for one computer.** `npm run dev` is a development server, and the databases have no password. Before the system is reachable from a network it needs https with `SECURE_COOKIES=true`, a web server for the built frontend, passwords for the databases, and backups.

Do not enter confidential information. Reports and questions are sent to the AI service.

## Architecture

```text
RSS feeds ──► FastAPI backend ◄──► React frontend
                 │
                 ├── MongoDB          news, analyses, decisions, shipments, scenarios, accounts
                 ├── Elasticsearch    search in analyzed and past events
                 ├── Gemini or EVREN  analyses, news filter, assistant; embeddings from Gemini
                 ├── searoute         ports and sea lanes, on this computer
                 └── IMF PortWatch    observed ship traffic
```

| Directory | Content |
|---|---|
| `backend/app/routes` | API addresses |
| `backend/app/services` | Calculations, AI calls and outside data |
| `backend/app/repositories` | Database access |
| `backend/app/models` | Structure and limits of requests and AI answers |
| `backend/data` | Past events and the [rules for them](backend/data/README.md) |
| `backend/scripts` | Demo, accounts, evaluation, case study |
| `frontend/src/pages`, `components` | Pages and their parts |
| `frontend/src/hooks`, `services` | Loading data from the API |

## Checks

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

```powershell
cd frontend
npm run lint
npm run build
```

The backend tests need no database, no key and no internet connection.

## License

See [LICENSE](LICENSE).
