import pandas as pd
import os

os.system('cls')

tickers = ['SPY', 'QQQ', 'IWM', 'VTI', 'VXUS', 'BND', 'GLD', 'VNQ']
all_dfs = []

for ticker in tickers:
    #Initializing
    df = pd.read_csv('Data/Raw/'+ticker+'.csv')
    df['Ticker'] = ticker

    #Cleaning
    df.rename(columns={'Price':'Day'}, inplace = True)
    df.drop(index=[0,1], inplace = True)

    colsToNum = ['Close','High','Low',"Open"]
    for col in colsToNum:
        df[col] = df[col].astype(float)

    df.Volume = df.Volume.astype(int)
    df.reset_index(inplace = True, drop = True)
    df.Day = pd.to_datetime(df.Day)
    all_dfs.append(df)

df = pd.concat(all_dfs, axis = 0, ignore_index = True)

print(df.head())
print(df.tail())
print(df.dtypes)
print(df.isna().sum())

df.to_csv('Data/Processed/etf_clean.csv', index = False)