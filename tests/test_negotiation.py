from fastapi.testclient import TestClient
from backend.app.main import app
client=TestClient(app)

def payload():
    return {
      "negotiation_id":"demo-001","item_name":"Industrial sensors","quantity":100,"currency":"USD","max_rounds":6,
      "buyer":{"max_total_price":12000,"min_delivery_days":10,"max_delivery_days":30,
               "min_sla_penalty_pct":2,"max_sla_penalty_pct":10,"payment_terms_days":60,"batna_price":12500},
      "supplier":{"min_total_price":9000,"min_delivery_days":15,"max_delivery_days":35,
                  "min_sla_penalty_pct":1,"max_sla_penalty_pct":8,"payment_terms_days":30,"batna_price":8500}
    }

def test_health():
    assert client.get("/health").json()["status"]=="ok"

def test_negotiation_agreement():
    r=client.post("/api/v1/negotiate",json=payload())
    assert r.status_code==200
    assert r.json()["outcome"]=="agreement"
    assert r.json()["agreed_terms"]["price"] <= 12000

def test_price_deadlock():
    p=payload()
    p["supplier"]["min_total_price"]=15000
    r=client.post("/api/v1/negotiate",json=p)
    assert r.json()["outcome"]=="deadlock"

def test_contract_only_after_agreement():
    p=payload()
    client.post("/api/v1/negotiate",json=p)
    r=client.get("/api/v1/contracts/demo-001/json")
    assert r.status_code==200
    assert r.json()["status"]=="DRAFT_FOR_LEGAL_REVIEW"
