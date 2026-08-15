-- date range by ETF
select
    ticker,
    min(day) as first_date,
    max(day) as last_date
from etf_analysis
group by ticker;


-- row count by ETF
select
    ticker,
    count(*) as row_count
from etf_analysis
group by ticker;


-- missing values
select
    count(*) - count(day) as missing_day,
    count(*) - count(close) as missing_close,
    count(*) - count(high) as missing_high,
    count(*) - count(low) as missing_low,
    count(*) - count(open) as missing_open,
    count(*) - count(volume) as missing_volume,
    count(*) - count(ticker) as missing_ticker
from etf_analysis;


-- duplicate day/ticker rows
select
    day,
    ticker,
    count(*) as duplicate_count
from etf_analysis
group by day, ticker
having count(*) > 1;


-- 10-year returns
with performance as (
    select
        ticker,
        first_value(close) over(
            partition by ticker
            order by day asc
        ) as first_close,
        first_value(close) over(
            partition by ticker
            order by day desc
        ) as last_close
    from etf_analysis
)
select distinct
    ticker,
    ((last_close - first_close) / first_close * 100) as return_pct
from performance
order by return_pct desc;


-- yearly returns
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


-- yearly high and low
select
    ticker,
    extract(year from day) as year,
    max(close) as high,
    min(close) as low
from etf_analysis
group by ticker, extract(year from day)
order by ticker, year;


-- yearly average volume
select
    ticker,
    extract(year from day) as year,
    avg(volume) as avg_volume
from etf_analysis
group by ticker, extract(year from day)
order by ticker, year;


-- monthly returns
with months as (
    select
        ticker,
        extract(year from day) as year,
        extract(month from day) as month,
        min(day) as first_date,
        max(day) as last_date
    from etf_analysis
    group by
        ticker,
        extract(year from day),
        extract(month from day)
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


-- daily returns
with days as (
    select
        ticker,
        day,
        close,
        lag(close) over(
            partition by ticker
            order by day asc
        ) as prev_close
    from etf_analysis
)
select
    ticker,
    day,
    ((close - prev_close) / prev_close * 100) as daily_return_pct
from days
order by ticker, day;