# imports
import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.dates as mdates
import math

from dotenv import load_dotenv
from matplotlib.ticker import PercentFormatter
from sqlalchemy import create_engine

# database connection
load_dotenv()

engine = create_engine(
    os.getenv("DATABASE_URL")
)

#sql queries / dataframes
# 10-year returns
ten_year_returns_query = """
with performance as (
    select
        ticker,
        first_value(close) over(partition by ticker order by day asc) as first_close,
        first_value(close) over(partition by ticker order by day desc) as last_close
    from etf_analysis
)
select distinct
    ticker,
    ((last_close - first_close) / first_close * 100) as return_pct
from performance
order by return_pct desc;
"""

total_returns = pd.read_sql(ten_year_returns_query, engine)


# yearly returns
yearly_returns_query = """
with years as (
    select
        ticker,
        extract(year from day) as year,
        min(day) as first_date,
        max(day) as last_date
    from etf_analysis
    group by ticker, extract(year from day)
)
select
    y.ticker,
    year,
    ((last_day.close - first_day.close) / first_day.close * 100) as yearly_return_pct
from years y
left join etf_analysis as first_day
    on y.ticker = first_day.ticker
    and y.first_date = first_day.day
left join etf_analysis as last_day
    on y.ticker = last_day.ticker
    and y.last_date = last_day.day
order by year, ticker;
"""

yearly_returns = pd.read_sql(yearly_returns_query, engine)


# yearly high and low
yearly_high_low_query = """
select
    ticker,
    extract(year from day) as year,
    max(close) as high,
    min(close) as low
from etf_analysis
group by ticker, extract(year from day)
order by ticker, year;
"""

yearly_high_low = pd.read_sql(yearly_high_low_query, engine)


# yearly average volume
yearly_volume_query = """
select
    ticker,
    extract(year from day) as year,
    avg(volume) as avg_volume
from etf_analysis
group by ticker, extract(year from day)
order by ticker, year;
"""

average_yearly_volume = pd.read_sql(yearly_volume_query, engine)


# monthly returns
monthly_returns_query = """
with months as (
    select
        ticker,
        extract(year from day) as year,
        extract(month from day) as month,
        min(day) as first_date,
        max(day) as last_date
    from etf_analysis
    group by ticker, extract(year from day), extract(month from day)
)
select
    m.ticker,
    year,
    month,
    ((last_day.close - first_day.close) / first_day.close * 100) as monthly_return_pct
from months m
left join etf_analysis as first_day
    on m.ticker = first_day.ticker
    and m.first_date = first_day.day
left join etf_analysis as last_day
    on m.ticker = last_day.ticker
    and m.last_date = last_day.day
order by ticker, year, month;
"""

monthly_returns = pd.read_sql(monthly_returns_query, engine)


# daily returns
daily_returns_query = """
with days as (
    select
        ticker,
        day,
        close,
        lag(close) over(partition by ticker order by day asc) as prev_close
    from etf_analysis
)
select
    ticker,
    day,
    ((close - prev_close) / prev_close * 100) as daily_return_pct
from days
order by ticker, day;
"""

daily_returns = pd.read_sql(daily_returns_query, engine)

# analysis
# cumulative growth
daily_returns['cumulative_growth'] = (1 + daily_returns['daily_return_pct']/100).groupby(daily_returns.ticker).cumprod()

# drawdown
running_peak = daily_returns.groupby("ticker")["cumulative_growth"].cummax()
daily_returns['drawdown'] = (daily_returns.cumulative_growth - running_peak)/running_peak
max_drawdown = daily_returns.groupby("ticker").drawdown.min()

# volatility
volatility = daily_returns.groupby("ticker")["daily_return_pct"].std()
annualized_volatility = volatility*math.sqrt(252)

# rolling volatility
annualized_rolling_volatility = daily_returns.groupby("ticker")["daily_return_pct"].rolling(30).std() *math.sqrt(252)
annualized_rolling_volatility.reset_index(level=0, drop=True, inplace=True)
daily_returns["rolling_volatility"]= annualized_rolling_volatility

# sharpe ratio
annualized_return = daily_returns.groupby("ticker")["daily_return_pct"].mean() *252
risk_free_rate = 2.18
sharpe_ratio = (annualized_return - risk_free_rate) / annualized_volatility

# correlation
returns_pivot = daily_returns.pivot(columns="ticker", values="daily_return_pct", index="day")
correlation = returns_pivot.corr()

# summary
summary = pd.DataFrame({"annualized_return_pct":annualized_return,"annualized_volatility_pct": annualized_volatility,"max_drawdown_pct": max_drawdown*100, "sharpe_ratio": sharpe_ratio})
summary.reset_index(inplace=True)
summary = summary.merge(total_returns, on="ticker")
summary.rename(columns={"return_pct": "total_return_pct"}, inplace=True)
summary = summary.round(2)
summary.to_csv("Data/processed/summary_metrics.csv", index=False)

# visualizations
sns.set_theme(style="ticks", context="notebook")
sns.set_palette("muted")

# cumulative growth
plt.figure(figsize=(12,6))
sns.lineplot(data=daily_returns, x="day", y="cumulative_growth", hue="ticker")
plt.title("10-Year Cumulative Growth by ETF")
plt.xlabel("Date")
plt.ylabel("Growth of $1 Investment")
plt.legend(title="ETF")
plt.tight_layout()

plt.savefig("images/Cumulative_growth.png", dpi=300, bbox_inches="tight")
plt.show()

# drawdown
drawdown_grid = sns.FacetGrid(daily_returns, col="ticker", col_wrap=4, height=3, sharex=True, sharey=True)
drawdown_grid.map_dataframe(sns.lineplot, x="day", y="drawdown")
drawdown_grid.set_titles("{col_name}")
drawdown_grid.set_axis_labels("Date", "Drawdown")
for ax in drawdown_grid.axes.flat:
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

drawdown_grid.fig.suptitle("ETF Drawdowns Over Time")
drawdown_grid.fig.tight_layout()

drawdown_grid.savefig("images/Drawdowns.png", dpi=300, bbox_inches="tight")
plt.show()

# maximum drawdown
plt.figure(figsize=(12,6))
plt.xlabel("Ticker")
plt.ylabel("Maximum Drawdown")
plt.title("ETF Maximum Drawdown")
sns.barplot(x=max_drawdown.index, y=max_drawdown.values)
plt.tight_layout()
plt.gca().yaxis.set_major_formatter(PercentFormatter(1))

plt.savefig("images/Maximum_Drawdown.png", dpi=300, bbox_inches="tight")
plt.show()

# volatilty
plt.figure(figsize=(12,6))
plt.xlabel("Tickers")
plt.ylabel("Annualized Volatility (%)")
plt.title("Annualized Volatility 2016-2025")
sns.barplot(x=annualized_volatility.index, y=annualized_volatility.values)
plt.tight_layout()

plt.savefig("images/Annualized_Volatility.png", dpi=300, bbox_inches="tight")
plt.show()

# rolling volatility
rolling_volatility_grid = sns.FacetGrid(daily_returns, col="ticker", col_wrap=4, height=3, sharex=True, sharey=True)
rolling_volatility_grid.map_dataframe(sns.lineplot, x="day", y="rolling_volatility")
rolling_volatility_grid.set_axis_labels("Date", "Rolling Volatility (%)")
rolling_volatility_grid.set_titles("{col_name}")
rolling_volatility_grid.fig.suptitle("Annualized Rolling Volatility")
for ax in rolling_volatility_grid.axes.flat:
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
rolling_volatility_grid.fig.tight_layout()

rolling_volatility_grid.savefig("images/Annualized_Rolling_volatility.png", dpi=300, bbox_inches="tight")
plt.show()

# sharpe ratio
plt.figure(figsize=(12,6))
plt.xlabel("Ticker")
plt.ylabel("Sharpe Ratio")
plt.title("ETF Sharpe Ratios 2016-2025")
sns.barplot(x=sharpe_ratio.index, y=sharpe_ratio.values)
plt.tight_layout()

plt.savefig("images/Sharpe_Ratio.png", dpi=300, bbox_inches="tight")
plt.show()

# correlation
plt.figure(figsize=(12,6))
sns.heatmap(correlation, annot=True, fmt=".2f", cmap="vlag", center=0)
plt.title("ETF Correlation 2016-2025")
plt.tight_layout()

plt.savefig("images/Correlation.png", dpi=300, bbox_inches="tight")
plt.show()