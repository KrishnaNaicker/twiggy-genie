def rupees(amount: int) -> str:
    """Write a price the Indian way: ₹272, ₹2,720 and ₹1,00,000."""
    digits = str(abs(amount))
    groups = [digits[-3:]]
    rest = digits[:-3]
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return f"{'-' if amount < 0 else ''}₹{','.join(groups)}"
