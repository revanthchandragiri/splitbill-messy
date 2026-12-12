from app.currency_utils import format_paise, parse_rupees_to_paise
from app.models import transfer_payload


def split_amount_paise(amount_paise: int, count: int) -> list[int]:
    """Split an amount across participants, giving each leftover Rs 1 to earlier names."""
    if amount_paise % 100 == 0:
        base, remainder = divmod(amount_paise // 100, count)
        return [(base + (1 if idx < remainder else 0)) * 100 for idx in range(count)]
    base, remainder = divmod(amount_paise, count)
    return [base + (1 if idx < remainder else 0) for idx in range(count)]


def balances_for(expenses: list[dict], members: list[str]) -> dict[str, int]:
    """Compute net balance in paise per member (positive means owed, negative means owes)."""
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount_paise = parse_rupees_to_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        shares = split_amount_paise(amount_paise, len(participants))
        balances[expense["payer"]] += amount_paise
        for person, share in zip(participants, shares, strict=True):
            balances[person] -= share
    return balances


def settle(expenses: list[dict], members: list[str]) -> list[dict[str, str]]:
    """Compute ordered settlement transfers from a group's expense history."""
    balances = balances_for(expenses, members)
    debtors = [[name, -balances[name]] for name in members if balances[name] < 0]
    creditors = [[name, balances[name]] for name in members if balances[name] > 0]
    transfers: list[dict[str, str]] = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, owed = debtors[i]
        creditor, due = creditors[j]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, format_paise(paid)))
        debtors[i][1] -= paid
        creditors[j][1] -= paid
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1
    return transfers
