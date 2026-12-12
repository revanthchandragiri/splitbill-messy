from app.config import currency_label


def format_summary(group_name: str, transfers: list[dict[str, str]]) -> str:
    """Format a human-readable summary line for a group's settlement transfers."""
    currency = currency_label()
    if not transfers:
        return f"{group_name} is settled"
    bits = [group_name]
    for transfer in transfers:
        bits.append(f"{transfer['from']} pays {transfer['to']} {currency} {transfer['amount']}")
    return " | ".join(bits)
