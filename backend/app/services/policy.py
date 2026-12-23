def buyer_accepts(price, delivery, penalty, payment, e):
    """Buyer-side private acceptance check. Never return the envelope itself."""
    buyer_price_limit = min(e.max_total_price, e.batna_price)
    return (
        price <= buyer_price_limit
        and e.min_delivery_days <= delivery <= e.max_delivery_days
        and e.min_sla_penalty_pct <= penalty <= e.max_sla_penalty_pct
        and payment <= e.payment_terms_days
    )


def supplier_accepts(price, delivery, penalty, payment, e):
    """Supplier-side private acceptance check. Never return the envelope itself."""
    supplier_price_floor = max(e.min_total_price, e.batna_price)
    return (
        price >= supplier_price_floor
        and e.min_delivery_days <= delivery <= e.max_delivery_days
        and e.min_sla_penalty_pct <= penalty <= e.max_sla_penalty_pct
        and payment >= e.payment_terms_days
    )


def legal_arbiter(terms, buyer, supplier):
    """Independent final validation against both parties' hard limits."""
    buyer_price_limit = min(buyer.max_total_price, buyer.batna_price)
    supplier_price_floor = max(supplier.min_total_price, supplier.batna_price)

    checks = {
        "buyer_price_and_batna_limit": terms["price"] <= buyer_price_limit,
        "supplier_price_and_batna_floor": terms["price"] >= supplier_price_floor,
        "buyer_delivery_window": buyer.min_delivery_days <= terms["delivery_days"] <= buyer.max_delivery_days,
        "supplier_delivery_window": supplier.min_delivery_days <= terms["delivery_days"] <= supplier.max_delivery_days,
        "buyer_sla_bounds": buyer.min_sla_penalty_pct <= terms["sla_penalty_pct"] <= buyer.max_sla_penalty_pct,
        "supplier_sla_bounds": supplier.min_sla_penalty_pct <= terms["sla_penalty_pct"] <= supplier.max_sla_penalty_pct,
        "buyer_payment_cap": terms["payment_terms_days"] <= buyer.payment_terms_days,
        "supplier_payment_floor": terms["payment_terms_days"] >= supplier.payment_terms_days,
    }
    return checks, all(checks.values())
