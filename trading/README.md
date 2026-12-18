# Eve Trading Lab

Self-contained **paper** trading bot environment as a single HTML file.

Open [`TradingBotLab.html`](./TradingBotLab.html) in a browser — no server required.

## What it includes

- **Smart Grid V3 / V4** automation with parameters taken from the CTRADER Drive archive (`.cbotset` files and Automate screenshots): `MaxOpenBuy`, `MaxOpenSell`, `PipStep`, `StopLossPips`, `FirstVolume`, `MaxSpread`, `AverageTakeProfit`, `VolumeExponent`, `IfCloseAllPositionsOnStop`
- **Martingale Forex** presets (`MaxRisk`, `TakeProfit`, `ProfitFactor`, `MartingaleCoeff`, `MaxOrders`)
- Multi-instance Automate sidebar, live candle chart, positions / history / equity / journal
- Simulated market (not live brokerage quotes)

## Safety

This is a **paper simulation** for research and UI/strategy experimentation only. It does not connect to a broker and is not financial advice.
