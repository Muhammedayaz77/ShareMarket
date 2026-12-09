from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP

# Angel One published NSE equity intraday schedule checked 09-Dec-2026.
# Rates are configurable here and must be re-verified before production use.
BROKERAGE_RATE = Decimal("0.001")
BROKERAGE_MIN = Decimal("5")
BROKERAGE_MAX = Decimal("20")
NSE_TRANSACTION_RATE = Decimal("0.000030699")  # 0.0030699%, both sides
STT_SELL_RATE = Decimal("0.00025")             # 0.025%, sell side
IPFT_RATE = Decimal("0.000000001")             # 0.0000001%, both sides
SEBI_RATE = Decimal("0.0000001")               # Rs 10 per crore, both sides
STAMP_DUTY_BUY_RATE = Decimal("0.00003")       # 0.003%, buy side
GST_RATE = Decimal("0.18")
DEFAULT_SLIPPAGE_BPS_PER_SIDE = Decimal("5")


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class ChargeBreakdown:
    brokerage: Decimal
    stt: Decimal
    exchange_transaction: Decimal
    ipft: Decimal
    sebi: Decimal
    stamp_duty: Decimal
    gst: Decimal
    estimated_slippage: Decimal
    total: Decimal


def estimate_intraday_equity_charges(entry_price: Decimal, exit_price: Decimal, quantity: int,
                                      slippage_bps_per_side: Decimal = DEFAULT_SLIPPAGE_BPS_PER_SIDE) -> ChargeBreakdown:
    if entry_price <= 0 or exit_price <= 0 or quantity <= 0:
        raise ValueError("Prices and quantity must be positive.")
    buy_turnover = entry_price * quantity
    sell_turnover = exit_price * quantity
    total_turnover = buy_turnover + sell_turnover
    brokerage = sum((max(BROKERAGE_MIN, min(BROKERAGE_MAX, value * BROKERAGE_RATE))
                     for value in (buy_turnover, sell_turnover)), Decimal("0"))
    exchange = total_turnover * NSE_TRANSACTION_RATE
    ipft = total_turnover * IPFT_RATE
    sebi = total_turnover * SEBI_RATE
    stt = sell_turnover * STT_SELL_RATE
    stamp = buy_turnover * STAMP_DUTY_BUY_RATE
    gst = (brokerage + exchange + ipft + sebi) * GST_RATE
    slippage = total_turnover * slippage_bps_per_side / Decimal("10000")
    components = [brokerage, stt, exchange, ipft, sebi, stamp, gst, slippage]
    rounded = [money(value) for value in components]
    total = money(sum(components, Decimal("0")))
    return ChargeBreakdown(*rounded, total)
