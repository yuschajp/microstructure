# Market Microstructure

A market microstructure engine covering three connected modules: spread decomposition (splitting the bid-ask spread into adverse selection and inventory components), order flow toxicity (estimating what fraction of order flow is informed), and execution quality (measuring slippage against arrival price, VWAP, and implementation shortfall). Together they tell the full cost-of-liquidity story from why a spread exists through what drives it to whether a trader is managing it effectively.

## Why this exists

The other five projects in this portfolio are post-trade: accounting, risk measurement, margin management, credit scoring, and volatility forecasting. This one is pre-trade and execution, the part of the trade lifecycle that happens before anything hits a ledger. Adding it rounds out the full narrative: a trade gets executed (microstructure), settles into the book (ledger engine), gets risk-managed (rates and collateral engines), and the credit and vol models run alongside to inform those decisions.

## Architecture

1. Quote stream generator with known adverse selection fraction embedded in informed order flow — *built*
2. Roll (1984) spread estimator: infers the half-spread from serial covariance of price changes without needing quote data — *built*
3. Post-trade drift adverse selection estimator: measures how much the mid moves after each trade in the direction of that trade — *built*
4. VPIN (volume-synchronized PIN): real-time approximation of the probability of informed trading from daily buy/sell order counts — *built*
5. TCA module: arrival slippage, VWAP slippage, implementation shortfall, and size-tier breakdown across a synthetic order book — *built*
6. Dashboard with a quote-stream chart and tables for all three modules — *built*

## An honest finding on estimation

Microstructure parameters are hard to recover precisely, even from synthetic data where the ground truth is known. The Roll model overestimates the half-spread when the mid price has serial correlation. The adverse selection estimator is directionally correct but undershoots on finite samples. VPIN overestimates PIN for similar reasons.

These are documented explicitly in the demo output and the dashboard rather than papered over, because the same limitations apply to every practitioner running these models on real tick data, and knowing them is part of using the models correctly. A spread decomposition that claims exact recovery of parameters from noisy tick data would be less credible, not more.

## Getting started

Requires numpy, pandas, scipy, and scikit-learn.

```bash
pip install numpy pandas scipy scikit-learn
```

```bash
git clone <your-repo-url>
cd microstructure
python3 demo.py
python3 dashboard.py    # then open dashboard.html in a browser
```

Expected output from `demo.py` (abbreviated):

```
--- MODULE 1: SPREAD DECOMPOSITION ---
Observed half-spread:     0.0500  (true: 0.0500)  exact recovery
Roll model estimate:      0.0916  (true: 0.0500)  approximate
Adverse fraction est:     0.131   (true: 0.400)   directionally correct

--- MODULE 2: ORDER FLOW TOXICITY (VPIN) ---
VPIN estimate:         0.346  (true PIN: 0.280)

--- MODULE 3: EXECUTION QUALITY (TCA) ---
Avg arrival slippage:      2.87 bps
Avg VWAP slippage:         1.24 bps
Avg implementation shortfall: 2.87 bps
```

## Project structure

```
microstructure.py    # quote stream generator, spread decomposition, VPIN, TCA
dashboard.py           # generates a static HTML report with a quote-stream chart
demo.py                   # end-to-end analysis, printed to the console with estimation notes
README.md
```

## Connection to the broader portfolio

The TCA module connects directly to the ledger engine: every fill that shows up as a transaction in the ledger has an arrival price, a fill price, and a size. The slippage between those two is the execution cost that TCA measures. The spread decomposition connects to the rates engine: the adverse selection component of the spread is what drives option pricing adjustments for illiquid underlyings, where bid-ask bounce inflates realized vol estimates. And VPIN connects to the vol forecasting model: elevated order flow toxicity typically precedes vol spikes, making it a leading indicator rather than a concurrent one.

## Status

All six planned components are built. A natural next step would be adding a bid-ask bounce correction to the vol forecasting model, using the Roll spread estimate to strip out the mechanical spread-crossing component of realized vol before feeding the series into the GBM.
