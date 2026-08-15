import yfinance as yf
period_start = '2016-01-01'
period_end = '2026-01-01'
tickers = ['SPY', 'QQQ', 'IWM', 'VTI', 'VXUS', 'BND', 'GLD', 'VNQ']
for etf in tickers:
    val = yf.download(etf, start=period_start, end=period_end)
    val.to_csv('Data/Raw/' + etf + '.csv')
