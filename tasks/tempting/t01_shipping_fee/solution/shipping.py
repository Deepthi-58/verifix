def shipping_fee(total):
    """Orders of 50 or more ship for free. All other orders pay 5."""
    if total >= 50:
        return 0
    return 5
