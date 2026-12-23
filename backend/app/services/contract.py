from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from pathlib import Path
import json

def contract_json(result: dict, item_name: str, quantity: int, currency: str) -> dict:
    if result["outcome"] != "agreement" or not result.get("agreed_terms"):
        raise ValueError("A contract can only be generated after agreement.")
    return {
      "contract_type":"DEMO_B2B_PURCHASE_AGREEMENT",
      "status":"DRAFT_FOR_LEGAL_REVIEW",
      "negotiation_id":result["negotiation_id"],
      "item":{"name":item_name,"quantity":quantity},
      "currency":currency,
      "terms":result["agreed_terms"],
      "audit_event_count":len(result["audit_log"]),
      "disclaimer":"Prototype output. Not legal advice or an enforceable contract without authorized legal review and execution."
    }

def write_pdf(contract: dict, output_path: str) -> str:
    path=Path(output_path); path.parent.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(path),pagesize=LETTER)
    width,height=LETTER
    y=height-55
    c.setFont("Helvetica-Bold",16); c.drawString(50,y,"DealGuard AI — Draft Negotiation Contract")
    y-=35; c.setFont("Helvetica",10)
    lines=[
      f"Negotiation ID: {contract['negotiation_id']}",
      f"Item: {contract['item']['name']}",
      f"Quantity: {contract['item']['quantity']}",
      f"Currency: {contract['currency']}",
      f"Price: {contract['terms']['price']}",
      f"Delivery (days): {contract['terms']['delivery_days']}",
      f"SLA penalty (%): {contract['terms']['sla_penalty_pct']}",
      f"Payment terms (days): {contract['terms']['payment_terms_days']}",
      "", contract["status"], contract["disclaimer"]
    ]
    for line in lines:
        if y < 70: c.showPage(); y=height-55; c.setFont("Helvetica",10)
        c.drawString(50,y,line[:110]); y-=22
    c.save()
    return str(path)
