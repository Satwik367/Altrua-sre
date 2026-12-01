# Altrua SRE

Autonomous AI-powered incident detection and auto-remediation mesh for distributed systems.
Review 2 build: **Copilot mode** (the system proposes, a human approves).

## What the system does

1. **Discovers servers** from a Google Cloud account and keeps their status up to date.
2. **Receives incidents** from Prometheus Alertmanager (webhook) or from the Chaos Injector (test alerts).
3. **Analyses each incident** in three steps:
   - **Runbook search (RAG):** TF-IDF search over the Markdown runbooks in `backend/runbooks`.
   - **Local LLM:** the alert and the runbook text are sent to a model running in Ollama. It must answer in strict JSON with a diagnosis, a confidence, one of 8 allowed actions and an Ansible playbook.
   - **Safety check:** fixed rules in code. Only allowed playbooks, forced human approval for risky actions, forced ESCALATE below 60 % confidence, no shell characters in targets, and the generated playbook is scanned for destructive commands.
4. **Shows the result** on the Incidents page: action, confidence, source, runbooks used, evidence, safety notes and the playbook.
5. **Carries out the approved fix** and writes an audit entry.

## How to run

```bash
# 1. Monitoring stack (Prometheus, Alertmanager, Grafana)
docker compose up -d

# 2. Local LLM
ollama pull qwen3.5:4b        # or another model; put its name in backend/.env
ollama serve

# 3. Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Linux / macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # Linux / macOS: cp .env.example .env
uvicorn app.main:app --reload --port 8000

# 4. Frontend
cd ../frontend
npm install
npm run dev                    # http://localhost:5173
```

Default accounts on a **fresh** database:

| Email | Password | Role |
|---|---|---|
| admin@altrua.local | admin123 | admin |
| operator@altrua.local | ops123 | operator |
| viewer@altrua.local | view123 | viewer (read-only) |

An existing `aether_enterprise.db` is kept and upgraded automatically (new columns are added on start-up).

## The three AI modes (the console always shows which one is active)

| Mode | When | What you see |
|---|---|---|
| **Local LLM** | Ollama is running and the model answers | Real diagnosis, confidence and generated playbook. Source: "Local LLM (model name)". |
| **Runbook rule** | Ollama is not reachable | No AI answer is invented. The action written in the best-matching runbook is used, with the approved playbook file. Confidence is shown as n/a. |
| **Mock** | `OLLAMA_MOCK=true` | Canned demo answers. No model is called. Never present these as LLM results. |

Use **Re-analyse with the LLM** on an incident after starting Ollama.

## What is real and what is not

| Feature | Status |
|---|---|
| Login, JWT, three roles | Real. Viewers cannot approve fixes or inject faults (403). |
| Google Cloud discovery and status sync | Real. |
| AWS, Azure, Oracle, DigitalOcean | **Demo data** (three sample servers). Labelled as such in the console. |
| Runbook search | Real (TF-IDF, no dense embeddings). |
| LLM diagnosis and playbook | Real when Ollama is running; see the modes above. |
| Safety check | Real, runs on every decision. |
| Node crash recovery | Real: a new VM is created through the Google Cloud API. The failed VM is deleted only if `DELETE_FAILED_INSTANCE=true`. |
| Other fixes (restart, scale out, clear cache, rollback) | `EXECUTION_MODE=simulate` (default): **not run**, and the console says so. `EXECUTION_MODE=ansible`: run with `ansible-playbook` over SSH. |
| Chaos Injector | Creates **test alerts**. Real load on the server only with `CHAOS_REAL=true` and Ansible mode. |
| Alerts from Prometheus | Real path: `POST /api/v1/alerts/webhook`. Needs `node_exporter` on the servers (port 9100). The backend writes `targets.json` for Prometheus automatically. Duplicate alerts are dropped. |
| Audit log | Real: every approve, chaos test and alert is recorded and listed on the Incidents page. |
| Two-factor login, email notifications | Not built. Shown as "coming later". |

## Measuring performance (for the report)

```bash
cd backend
python scripts/benchmark_llm.py --runs 3
```

Runs ten test alerts through runbook search, the LLM and the safety check, prints the
runbook hit rate, search time, LLM response time, how often the LLM agrees with the
runbook, and writes `benchmark_results.csv`. Run it with Ollama on your own machine.

`GET /api/v1/incidents/stats` returns live figures from the app: counts, average
analysis time and average time from incident to resolution.

## Testing

```bash
# backend running on a fresh database
python tests/api_smoke_test.py runbook      # Ollama stopped
python tests/api_smoke_test.py llm          # Ollama running
```

## Notes

- Ansible does not run on native Windows. For `EXECUTION_MODE=ansible` run the backend in WSL or Linux.
- `backend/gcp_key.json`, `backend/.env` and the database contain secrets. They are listed in `.gitignore`; do not commit or share them.
- `inject_button.py`, `inject_button2.py` and `rename.py` are old one-time helper scripts with fixed Windows paths. They are not needed to run the project.
