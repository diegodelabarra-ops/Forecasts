# MODELO OFICIAL DE TREND BO E PO

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# File name
file_name = 'POBO Price model.xlsx'

try:
    # 1. Load Data
    # --- ADJUSTMENT: Using read_excel as requested ---
    # We still use header=0 (first row is column names) and index_col=0 (first col is index)
    try:
        df = pd.read_excel(file_name, header=0, index_col=0)
        print("Successfully loaded file using pd.read_excel.")
    except Exception as e:
        print(f"Failed to read as Excel: {e}")
        print("Reverting to pd.read_csv, as the file appears to be a CSV.")
        df = pd.read_csv(file_name, header=0, index_col=0)

    # 2. Clean Data
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')
    df = df.set_index('Date')
    df = df[['FCPOc1', 'BOc1', 'POGO100']]
    df = df.apply(pd.to_numeric, errors='coerce')
    df = df.dropna()

    # 3. Engineer Strategy Features (on the full dataset)
    short_window = 20
    long_window = 50
    
    df['BOc1_SMA_Short'] = df['BOc1'].rolling(window=short_window).mean()
    df['BOc1_SMA_Long'] = df['BOc1'].rolling(window=long_window).mean()
    df['BOc1_Bullish'] = df['BOc1_SMA_Short'] > df['BOc1_SMA_Long']
    
    df['POGO_Bullish'] = df['POGO100'] < 40
    df['POGO_Bearish'] = df['POGO100'] > 60
    
    # 4. Define Strategy Position (on the full dataset)
    df['Signal'] = 0
    long_condition = (df['BOc1_Bullish'] == True) & (df['POGO_Bullish'] == True)
    df.loc[long_condition, 'Signal'] = 1
    
    short_condition = (df['BOc1_Bullish'] == False) & (df['POGO_Bearish'] == True)
    df.loc[short_condition, 'Signal'] = -1
    
    df['Position'] = df['Signal'].replace(0, np.nan).ffill().fillna(0)
    
    # 5. Calculate Returns (on the full dataset)
    df['Market_Returns'] = df['FCPOc1'].pct_change()
    df['Strategy_Returns'] = df['Position'].shift(1) * df['Market_Returns']
    
    df = df.dropna()
    
    # 6. Filter for 2024
    df_2024 = df[df.index >= '2024-01-01'].copy()
    
    if df_2024.empty:
        print("No data available for the year 2024 and onwards.")
    else:
        print(f"Backtest starting from: {df_2024.index.min()}")

        # 7. Recalculate Cumulative Returns (on the 2024+ data)
        df_2024['Cumulative_Market'] = (1 + df_2024['Market_Returns']).cumprod()
        df_2024['Cumulative_Strategy'] = (1 + df_2024['Strategy_Returns']).cumprod()
        
        print("\nBacktest results for 2024+ (last 5 days):")
        print(df_2024[['Market_Returns', 'Strategy_Returns', 'Cumulative_Market', 'Cumulative_Strategy']].tail())

        # 8. Visualize Results (for 2024+)
        
        # --- Plot 1: Cumulative Returns ---
        plt.figure(figsize=(12, 7))
        plt.plot(df_2024['Cumulative_Market'], label='Buy & Hold FCPOc1 (from 2024)')
        plt.plot(df_2024['Cumulative_Strategy'], label='Strategy (from 2024)')
        plt.title('Strategy Cumulative Returns vs. Buy & Hold (2024 onwards)')
        plt.legend()
        plt.ylabel('Cumulative Returns (Index, 1.0 = Start)')
        plt.xlabel('Date')
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()
        plt.savefig('strategy_performance_2024.png')
        plt.close()

        # --- Plot 2: Trade Signals ---
        df_plot = df_2024.copy()
        
        df_plot['Signal_Change'] = df_plot['Signal'].diff()
        buy_signals = df_plot[df_plot['Signal_Change'] > 0]
        sell_signals = df_plot[df_plot['Signal_Change'] < 0]

        plt.figure(figsize=(14, 8))
        plt.plot(df_plot['FCPOc1'], label='FCPOc1 Price', alpha=0.8, color='b')
        
        plt.plot(buy_signals.index, buy_signals['FCPOc1'], '^', markersize=10, color='g', label='Go Long Signal')
        plt.plot(sell_signals.index, sell_signals['FCPOc1'], 'v', markersize=10, color='r', label='Go Short/Neutral Signal')
        
        plt.title('FCPOc1 Price with Strategy Signals (2024 onwards)')
        plt.legend()
        plt.ylabel('FCPOc1 Price')
        plt.xlabel('Date')
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()
        plt.savefig('strategy_signals_2024.png')
        plt.close()

        # 9. Save and Report
        output_csv = 'strategy_backtest_results_2024.csv'
        df_2024.to_csv(output_csv)
        print(f"\nFull strategy backtest for 2024+ saved to {output_csv}")

except Exception as e:
    print(f"An error occurred during the strategy analysis: {e}")