# DealGuard AI — Autonomous B2B Negotiation

A solo-build MVP for the HiDevs PS 02 challenge: bounded buyer/supplier negotiation,
policy validation, agreement/deadlock handling, contract JSON/PDF, and audit events.

## Important
This starter includes a deterministic negotiation engine and a clearly isolated Lyzr
integration adapter. It does NOT claim that Lyzr Agent API, Automata, Safe AI, or AIMS
are connected until real credentials/endpoints are configured and tested. Do not
represent the local policy validator as Lyzr Safe AI. Contracts are demo artifacts,
not legal advice or legally enforceable documents without appropriate review.

## Windows PowerShell
```powershell
cd "C:\Users\MITHUN KC\DealGuard-AI"
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn backend.app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Main endpoints
- `GET /health`
- `POST /api/v1/negotiate` — run bounded negotiation
- `POST /api/v1/contracts/{negotiation_id}/pdf` — generate PDF from agreement
- `GET /api/v1/negotiations/{negotiation_id}` — inspect result and audit log

## Demo
Use `sample_data/demo_negotiation.json` as the JSON request body for
`POST /api/v1/negotiate`.

## Architecture
- `negotiation.py`: deterministic proposal and concession simulation
- `policy.py`: hard buyer/supplier bounds and legal/policy arbiter
- `audit.py`: append-only in-memory event log for prototype
- `contract.py`: agreed terms -> contract JSON and PDF
- `lyzr_adapter.py`: integration boundary for real Lyzr agents/Automata/AIMS

## Before submission
1. Connect actual Lyzr agents and record evidence of calls.
2. Configure Safe AI guardrails and test rejected proposals.
3. Send audit events to Lyzr AIMS (the current audit store is local/in-memory).
4. Add authentication, persistent database, and production security.
5. Run tests and include honest measured results in README/demo.
