# Angel One Account Profile and NIFTY Option Chain

## My Profile & Funds

The **My Profile & Funds** page reads the authenticated Angel One profile, RMS funds/margins, current broker positions, demat holdings and trade book from SmartAPI. It displays broker-reported available cash and net funds separately from the application's configured ₹5,000 risk-budget setting.

The SmartAPI profile response documents client code, holder name, exchanges, products and broker ID. It does not promise a 16-digit demat BO ID in the profile response. The UI shows the BO ID only when Angel One includes it in holding data; otherwise it clearly reports that the API did not supply it. Never infer a demat number from a client code.

If an account sub-endpoint is unavailable, the page displays a partial-data warning instead of treating missing balances as zero. Broker account data requires a current Angel One session and may need a fresh login after the server process restarts.

## NIFTY Option Chain

1. Connect Angel One.
2. Select **NIFTY Option Chain** in the sidebar.
3. Click **Sync NIFTY contracts** to import current NIFTY index-option contracts from the official Angel One instrument master.
4. Click **Refresh option chain** and choose an expiry / strike range.

The page displays CE and PE LTP, current OI, volume, IV, Delta, Gamma, Theta and Vega, plus visible ITM / ATM / OTM classification. The ATM strike is selected from the live NIFTY spot quote and available listed strikes. Option quotes are requested in batches of at most 50 tokens, respecting the documented quote API limit.

Angel One's Option Greeks endpoint returns Delta, Gamma, Theta, Vega and IV for active NSE option contracts. It does not provide expired-option Greeks. The application does not substitute Black–Scholes estimates when broker values are missing.

Angel One FULL quotes provide current OI but do not directly provide change in OI. The UI's **Δ OI** is therefore calculated between the current refresh and the previous snapshot saved by this application. The first refresh has no prior baseline and shows —. This is not exchange-day OI change.

All displayed quotes and Greeks are broker-sourced snapshots with a received timestamp. They are not guaranteed streaming values; refresh the page during market hours for a newer snapshot. This page is for analysis only and does not place orders. Auto trading remains OFF and live order controls remain locked.
