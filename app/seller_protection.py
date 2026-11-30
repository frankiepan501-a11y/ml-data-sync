"""Brazil native-order seller protection, verified against October official exports.

Unknown/mixed protection is a reconciliation exception, never silently zero cost.
"""
from decimal import Decimal, InvalidOperation


def seller_covered(order):
    payments = order.get('payments') or []
    covered = [p for p in payments if p.get('status_detail') == 'bpp_covered']
    if not covered:
        return False
    def amount(value):
        try:
            result = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError('seller protection has invalid amount') from None
        if not result.is_finite() or result < 0:
            raise ValueError('seller protection has invalid amount')
        return result
    prefix = f"seller protection needs reconciliation order={order.get('id')}"
    # Only the fully seller-covered native BRL case has independent A/B evidence.
    if order.get('currency_id') != 'BRL' or order.get('status') != 'cancelled':
        raise ValueError(prefix + ': unsupported currency/status')
    for p in payments:
        if p in covered:
            if (p.get('status') != 'refunded' or p.get('currency_id') != 'BRL'
                    or amount(p.get('transaction_amount')) <= 0
                    or amount(p.get('transaction_amount_refunded')) != amount(p.get('transaction_amount'))):
                raise ValueError(prefix + ': incomplete covered payment')
        elif p.get('status') not in ('rejected', 'cancelled'):
            raise ValueError(prefix + ': mixed payment outcome')
    total = amount(order.get('total_amount'))
    if total <= 0 or sum(amount(p.get('transaction_amount')) for p in covered) != total:
        raise ValueError(prefix + ': protected amount does not match order')
    if not order.get('date_closed'):
        raise ValueError(prefix + ': missing original close date')
    return True
