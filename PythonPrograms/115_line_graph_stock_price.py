import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import matplotlib.dates as mdates

# Generate fake stock data with OHLC + Volume
np.random.seed(42)
days = 180
start_date = datetime(2026, 1, 1)
dates = [start_date + timedelta(days=i) for i in range(days)]

# Simulate price with open, high, low, close
price = 150
opens, highs, lows, closes, volumes = [], [], [], [], []

for i in range(days):
    daily_change = np.random.normal(0.001, 0.02) # drift + volatility
    open_price = price
    close_price = price * (1 + daily_change)
    
    # Intraday high/low wicks
    high_price = max(open_price, close_price) * (1 + abs(np.random.normal(0, 0.01)))
    low_price = min(open_price, close_price) * (1 - abs(np.random.normal(0, 0.01)))
    
    # Occasional bigger moves
    if np.random.rand() < 0.05:
        close_price *= (1 + np.random.choice([-0.045, 0.055]))
        high_price = max(high_price, close_price)
        low_price = min(low_price, close_price)
    
    # Volume: higher on big price moves
    base_vol = 1_200_000
    vol_multiplier = 1 + 5 * abs(daily_change)
    volume = int(np.random.normal(base_vol * vol_multiplier, 200_000))
    
    opens.append(open_price)
    highs.append(high_price)
    lows.append(low_price)
    closes.append(close_price)
    volumes.append(max(volume, 100_000))
    
    price = close_price # next day opens at previous close

df = pd.DataFrame({
    'Date': dates,
    'Open': opens,
    'High': highs,
    'Low': lows,
    'Close': closes,
    'Volume': volumes
})

# Add technical indicators
df['MA20'] = df['Close'].rolling(window=20).mean()
df['MA50'] = df['Close'].rolling(window=50).mean()

# Plot with two subplots: price and volume
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True, 
                               gridspec_kw={'height_ratios': [3, 1], 'hspace': 0.05})

# Price plot
ax1.plot(df['Date'], df['Close'], label='Close Price', color='#1f77b4', linewidth=2)
ax1.plot(df['Date'], df['MA20'], label='20-Day MA', color='#ff7f0e', linewidth=1.5, alpha=0.8)
ax1.plot(df['Date'], df['MA50'], label='50-Day MA', color='#d62728', linewidth=1.5, alpha=0.8)
ax1.fill_between(df['Date'], df['Close'], alpha=0.08, color='#1f77b4')

ax1.set_title('Fake Stock: Price & Volume Simulation', fontsize=16, fontweight='bold', pad=15)
ax1.set_ylabel('Price (USD)', fontsize=11)
ax1.grid(True, alpha=0.25, linestyle='--')
ax1.legend(loc='upper left', framealpha=0.9)
ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))

# Highlight highest and lowest close
max_idx = df['Close'].idxmax()
min_idx = df['Close'].idxmin()
ax1.scatter(df.loc[max_idx, 'Date'], df.loc[max_idx, 'Close'], color='green', s=50, zorder=5)
ax1.scatter(df.loc[min_idx, 'Date'], df.loc[min_idx, 'Close'], color='red', s=50, zorder=5)
ax1.annotate(f"High: ${df.loc[max_idx, 'Close']:.2f}", 
             (df.loc[max_idx, 'Date'], df.loc[max_idx, 'Close']),
             textcoords="offset points", xytext=(0,10), ha='center', fontsize=9)
ax1.annotate(f"Low: ${df.loc[min_idx, 'Close']:.2f}", 
             (df.loc[min_idx, 'Date'], df.loc[min_idx, 'Close']),
             textcoords="offset points", xytext=(0,-15), ha='center', fontsize=9)

# Volume bars
colors = ['#2ca02c' if df.loc[i, 'Close'] >= df.loc[i, 'Open'] else '#d62728' for i in range(len(df))]
ax2.bar(df['Date'], df['Volume'], color=colors, alpha=0.6, width=0.8)
ax2.set_ylabel('Volume', fontsize=11)
ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1e6:.1f}M'))
ax2.grid(True, alpha=0.25, linestyle='--')

# Format x-axis dates
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
plt.setp(ax2.xaxis.get_majorticklabels(), rotation=0, ha='center')
ax2.set_xlabel('Date', fontsize=11)

plt.tight_layout()
plt.show()
# To save: plt.savefig('enhanced_stock_chart.png', dpi=150, bbox_inches='tight')