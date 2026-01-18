# ETF Rotation Strategy

## Overview

The ETF Rotation Strategy is a **buy low, sell high** strategy that trades in selected ETFs with high liquidity. It identifies the most fallen ETF daily and buys it, then uses trailing profit to lock in gains.

## Why ETFs?

1. **Lower Risk** - Diversified compared to individual stocks
2. **Tradeable** - Unlike mutual funds, can be bought/sold intraday
3. **Low Expense Ratio** - Minimal management fees
4. **High Liquidity** - Selected ETFs have high trading volumes

## Supported ETFs (43 Total)

### Index ETFs
- **NIFTYBEES** - Nifty 50 ETF
- **BANKBEES** - Bank Nifty ETF
- **JUNIORBEES** - Nifty Next 50 ETF
- **NIF100BEES** - Nifty 100 ETF
- **MID150BEES** - Nifty Midcap 150 ETF
- **MONIFTY500** - Nifty 500 ETF

### Sector ETFs
- **ITBEES** - IT Sector
- **CONSUMBEES** - Consumption
- **PHARMABEES** - Pharma
- **INFRABEES** - Infrastructure
- **PSUBNKBEES** - PSU Banks
- **PVTBANIETF** - Private Banks
- **AUTOBEES** - Auto Sector
- **FMCGIETF** - FMCG
- **BFSI** - Banking & Financial Services
- **MOREALTY** - Real Estate

### Commodity ETFs
- **GOLDBEES** - Gold
- **SILVERBEES** - Silver
- **COMMOIETF** - Commodities

### Strategy ETFs
- **ALPHA** / **ALPL30IETF** - Alpha Low Volatility
- **LOWVOLIETF** - Low Volatility
- **MOM100** / **MOM30IETF** - Momentum
- **MOVALUE** - Value
- **ESG** - ESG (Environmental, Social, Governance)

### Size-based ETFs
- **SMALLCAP** - Small Cap
- **MIDCAP** - Mid Cap
- **MIDSMALL** - Mid-Small Cap
- **HDFCSML250** - HDFC Small Cap 250
- **MNC** - Multinational Companies

### Bond/Gilt ETFs
- **GILT5YBEES** - 5 Year Gilt
- **LTGILTBEES** - Long Term Gilt
- **SDL26BEES** - SDL 2026
- **EBBETF0433** - Bharat Bond

### Others
- **CPSEETF** - CPSE (Central Public Sector Enterprises)
- **ICICIB22** - ICICI Bharat 22
- **HNGSNGBEES** - Hang Seng
- **MAKEINDIA** - Make in India
- **MAFANG** - MAFANG (Emerging Tech)
- **HEALTHY** - Healthcare
- **TNIDETF** - TN Investment

## Strategy Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| **DMA Period** | 10 days | Moving average period for fall calculation |
| **Profit Threshold** | 6.5% | Start trailing profit at this gain |
| **Trailing Stop** | 0.5% | Stop loss below peak price |
| **Loss Threshold** | 4% | Average down if loss exceeds this |
| **Max Positions** | 40 | Divide networth by 40 for position size |
| **Max Fallen Check** | 3 | Check top 3 fallen ETFs daily |
| **Daily Trade Limit** | 1 | Maximum 1 buy per day |

## Strategy Logic

### Buying Strategy

1. **Calculate Fall Indicator**
   ```
   Fall % = (CMP - 10-day DMA) / CMP × 100
   ```
   - CMP = Current Market Price
   - DMA = 10-day Moving Average

2. **Sort ETFs**
   - Sort all ETFs by Fall %
   - Most negative = Most fallen

3. **Check Top 3 Fallen ETFs**
   - **1st ETF**: If not in portfolio → Buy
   - **1st ETF**: If in portfolio with >4% loss → Average down
   - **1st ETF**: If in portfolio with <4% loss → Skip, check 2nd
   - **2nd ETF**: Apply same rules
   - **3rd ETF**: Apply same rules
   - If all 3 skipped → No trade today

4. **Position Sizing**
   ```
   Investment = Networth / 40
   Networth = Available Cash + Portfolio Value
   Quantity = Investment / Current Price
   ```

5. **Daily Limit**
   - Maximum 1 buy order per day
   - Prevents overtrading

### Selling Strategy

1. **Monitor Profit**
   - Calculate: `Profit % = (CMP - Entry Price) / Entry Price × 100`

2. **Start Trailing**
   - When Profit > 6.5% → Start trailing
   - Track peak price

3. **Update Peak**
   - If price rises → Update peak
   - Trailing stop = Peak × (1 - 0.5%)

4. **Exit**
   - When price drops 0.5% below peak → Sell
   - Locks in most of the profit

## Example Scenario

### Day 1: Buy
- **NIFTYBEES** is most fallen: -3.5% below 10-day DMA
- Not in portfolio → Buy
- Networth = ₹500,000
- Position size = ₹500,000 / 40 = ₹12,500
- Price = ₹250
- Quantity = 12,500 / 250 = 50 units

### Day 5: Profit Rises
- Entry: ₹250
- Current: ₹267 (6.8% profit)
- Profit > 6.5% → Start trailing
- Peak = ₹267
- Stop = ₹267 × 0.995 = ₹265.67

### Day 6: Price Rises Further
- Current: ₹270 (8% profit)
- New Peak = ₹270
- New Stop = ₹270 × 0.995 = ₹268.65

### Day 7: Trailing Stop Hit
- Current: ₹268 (drops below ₹268.65)
- Sell at ₹268
- Profit = (₹268 - ₹250) × 50 = ₹900 (7.2%)

## Running the Strategy

```bash
# Backtest with paper broker
python main.py --mode backtest --broker paper --strategy etf --symbols NIFTYBEES,BANKBEES,GOLDBEES --timeframe ONE_DAY

# Live trading with Angel One
python main.py --mode live --broker angel_one --strategy etf --symbols NIFTYBEES,BANKBEES,GOLDBEES --timeframe ONE_DAY
```

## Important Notes

1. **ETF Tokens** - The Angel One tokens in `symbol_mapper.py` are placeholders. You need to verify actual tokens from Angel One API.

2. **Daily Timeframe** - This strategy works best with daily bars (ONE_DAY timeframe), not intraday.

3. **Capital Required** - Minimum ₹50,000 recommended (₹50,000 / 40 = ₹1,250 per position).

4. **Risk Management** - The 4% loss threshold prevents averaging down too much.

5. **Trailing Profit** - The 6.5% threshold ensures you only trail when there's meaningful profit.

## Next Steps

1. **Verify ETF Tokens** - Get actual Angel One tokens for all 43 ETFs
2. **Backtest** - Run historical backtests to validate strategy
3. **Paper Trade** - Test with paper broker before live trading
4. **Optimize Parameters** - Adjust DMA period, thresholds based on backtest results

