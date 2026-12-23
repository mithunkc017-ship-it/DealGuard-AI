from backend.app.models import NegotiationRequest, Proposal
from backend.app.services.audit import event
from backend.app.services.policy import legal_arbiter


def _intersect_ranges(buyer_min, buyer_max, supplier_min, supplier_max):
    low = max(buyer_min, supplier_min)
    high = min(buyer_max, supplier_max)
    return (low, high) if low <= high else None


def run_negotiation(req: NegotiationRequest) -> dict:
    """
    Deterministic, explainable two-party bargaining simulation.

    Each side's proposal strategy receives only its own reservation boundary
    plus the public negotiation progress. The other side's private envelope is
    not included in proposal or audit payloads.
    """
    buyer, supplier = req.buyer, req.supplier
    audit, rounds = [], []

    buyer_limit = min(buyer.max_total_price, buyer.batna_price)
    supplier_floor = max(supplier.min_total_price, supplier.batna_price)

    audit.append(event("negotiation_started", req.negotiation_id, {
        "item": req.item_name,
        "quantity": req.quantity,
        "round_limit": req.max_rounds,
        "private_envelopes": "isolated from the public proposal transcript"
    }))

    if supplier_floor > buyer_limit:
        audit.append(event("deadlock_detected", req.negotiation_id, {
            "reason": "No mutually acceptable price range exists."
        }))
        return {
            "negotiation_id": req.negotiation_id,
            "outcome": "deadlock",
            "agreed_terms": None,
            "rounds": [],
            "audit_log": audit,
            "message": "Deadlock: the parties' private price limits do not overlap."
        }

    delivery_range = _intersect_ranges(
        buyer.min_delivery_days, buyer.max_delivery_days,
        supplier.min_delivery_days, supplier.max_delivery_days
    )
    sla_range = _intersect_ranges(
        buyer.min_sla_penalty_pct, buyer.max_sla_penalty_pct,
        supplier.min_sla_penalty_pct, supplier.max_sla_penalty_pct
    )
    payment_low = supplier.payment_terms_days
    payment_high = buyer.payment_terms_days

    if not delivery_range or not sla_range or payment_low > payment_high:
        audit.append(event("deadlock_detected", req.negotiation_id, {
            "reason": "No overlap in delivery, SLA, or payment constraints."
        }))
        return {
            "negotiation_id": req.negotiation_id,
            "outcome": "deadlock",
            "agreed_terms": None,
            "rounds": [],
            "audit_log": audit,
            "message": "Deadlock: non-price policy constraints do not overlap."
        }

    # Buyer starts low and gradually concedes upward toward its own limit.
    # Supplier starts high and gradually concedes downward toward its own floor.
    buyer_opening = buyer_limit * 0.70
    supplier_opening = supplier_floor * 1.30
    buyer_span = max(0.0, buyer_limit - buyer_opening)
    supplier_span = max(0.0, supplier_opening - supplier_floor)

    # Both parties use a smooth, increasing concession curve.
    # The strategy uses only the actor's own reservation boundary.
    for round_no in range(1, req.max_rounds + 1):
        progress = round_no / req.max_rounds
        concession = progress ** 1.35

        buyer_offer = buyer_opening + buyer_span * concession
        supplier_ask = supplier_opening - supplier_span * concession

        buyer_offer = round(min(buyer_offer, buyer_limit), 2)
        supplier_ask = round(max(supplier_ask, supplier_floor), 2)

        # Shared non-price terms are selected from the feasible intersection.
        delivery = round((delivery_range[0] + delivery_range[1]) / 2)
        penalty = round((sla_range[0] + sla_range[1]) / 2, 2)
        payment = round((payment_low + payment_high) / 2)

        crossed = buyer_offer >= supplier_ask
        if crossed:
            agreed_price = round((buyer_offer + supplier_ask) / 2, 2)
            terms = {
                "round": round_no,
                "price": agreed_price,
                "delivery_days": delivery,
                "sla_penalty_pct": penalty,
                "payment_terms_days": payment,
            }
            checks, valid = legal_arbiter(terms, buyer, supplier)
            rounds.append(Proposal(
                round=round_no, price=buyer_offer, delivery_days=delivery,
                sla_penalty_pct=penalty, payment_terms_days=payment,
                proposed_by="buyer", status="accepted" if valid else "rejected",
                reason="Buyer and supplier price ranges crossed; final arbiter validation passed."
                       if valid else "Final arbiter rejected one or more hard policy checks."
            ))
            rounds.append(Proposal(
                round=round_no, price=supplier_ask, delivery_days=delivery,
                sla_penalty_pct=penalty, payment_terms_days=payment,
                proposed_by="supplier", status="accepted" if valid else "rejected",
                reason="Supplier accepted the negotiated overlap; final arbiter validation passed."
                       if valid else "Final arbiter rejected one or more hard policy checks."
            ))
            audit.append(event("round_concessions", req.negotiation_id, {
                "round": round_no,
                "buyer_offer": buyer_offer,
                "supplier_ask": supplier_ask,
                "buyer_concession_progress": round(concession, 4),
                "supplier_concession_progress": round(concession, 4),
                "ranges_crossed": True
            }))
            audit.append(event("legal_arbiter_validation", req.negotiation_id, {
                "round": round_no, "checks": checks, "passed": valid
            }))
            if valid:
                audit.append(event("agreement_reached", req.negotiation_id, {
                    "round": round_no, "terms": terms
                }))
                return {
                    "negotiation_id": req.negotiation_id,
                    "outcome": "agreement",
                    "agreed_terms": terms,
                    "rounds": rounds,
                    "audit_log": audit,
                    "message": f"Agreement reached in round {round_no}; all final policy checks passed."
                }

        else:
            rounds.append(Proposal(
                round=round_no, price=buyer_offer, delivery_days=delivery,
                sla_penalty_pct=penalty, payment_terms_days=payment,
                proposed_by="buyer", status="countered",
                reason="Buyer counteroffer; within buyer-side strategy boundary."
            ))
            rounds.append(Proposal(
                round=round_no, price=supplier_ask, delivery_days=delivery,
                sla_penalty_pct=penalty, payment_terms_days=payment,
                proposed_by="supplier", status="countered",
                reason="Supplier counteroffer; within supplier-side strategy boundary."
            ))
            audit.append(event("round_concessions", req.negotiation_id, {
                "round": round_no,
                "buyer_offer": buyer_offer,
                "supplier_ask": supplier_ask,
                "buyer_concession_progress": round(concession, 4),
                "supplier_concession_progress": round(concession, 4),
                "ranges_crossed": False
            }))

    audit.append(event("deadlock_detected", req.negotiation_id, {
        "reason": "Maximum negotiation rounds reached before offers crossed."
    }))
    return {
        "negotiation_id": req.negotiation_id,
        "outcome": "deadlock",
        "agreed_terms": None,
        "rounds": rounds,
        "audit_log": audit,
        "message": "Deadlock: no agreement was reached within the configured round limit."
    }
