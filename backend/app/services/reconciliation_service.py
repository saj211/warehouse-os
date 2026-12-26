from decimal import Decimal


def compare_stock_quantities(
    internal_quantity: Decimal,
    external_quantity: Decimal
) -> dict:

    difference = (
        internal_quantity - external_quantity
    )

    if difference == Decimal("0"):
        status = "matched"

    else:
        status = "mismatch"

    return {
        "internal_quantity": internal_quantity,
        "external_quantity": external_quantity,
        "difference": difference,
        "status": status
    }
