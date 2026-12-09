# Intraday equity charge model

Charge schedule reviewed on 09-Dec-2026 against Angel One's published pricing pages.

| Component | NSE equity intraday assumption | Treatment |
|---|---:|---|
| Brokerage | Lower of ₹20 or 0.1% per executed order, minimum ₹5 | Each executed side |
| NSE transaction charge | 0.0030699% | Buy + sell turnover |
| STT | 0.025% | Sell turnover |
| IPFT | 0.0000001% | Buy + sell turnover |
| SEBI turnover fee | ₹10 per crore | Buy + sell turnover |
| Stamp duty | 0.003% | Buy turnover |
| GST | 18% | Brokerage + exchange transaction + IPFT + SEBI |
| Slippage estimate | 5 bps per side by default | Estimated, not a statutory charge |

Sources:
- https://www.angelone.in/exchange-transaction-charges
- https://www.angelone.in/support/charges-and-cashbacks/brokerage-charges
- https://www.angelone.in/support/charges-and-cashbacks/stt-securities-transaction-tax

## Important limitations

- The rates may change. Re-check Angel One's current pricing and actual contract notes before using live orders.
- State-specific stamp duty, actual executed prices, brokerage discount eligibility, partial fills, exchange-specific rates and rounding may change the final bill.
- The model is an estimate for risk planning and backtesting, not a replacement for Angel One's contract note.
- Slippage is a configurable estimate, not a broker fee.
- The app should reconcile actual executed trades and contract-note charges before declaring realized net P&L final.
