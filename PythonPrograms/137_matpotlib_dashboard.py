import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from pathlib import Path
from typing import Optional, List
import numpy as np

plt.style.use('seaborn-v0_8-darkgrid') # Nice default style

class DashboardPlotter:
    """Load CSV and plot 4-chart dashboard in one figure."""

    def __init__(self, csv_path: str, figsize: tuple = (16, 10)):
        self.csv_path = Path(csv_path)
        self.figsize = figsize
        self.df: Optional[pd.DataFrame] = None

    def load_data(self, **read_csv_kwargs) -> "DashboardPlotter":
        """Load CSV. Pass encoding='utf-8', parse_dates=['date'], etc."""
        self.df = pd.read_csv(self.csv_path, **read_csv_kwargs)
        print(f"Loaded {self.df.shape[0]} rows, {self.df.shape[1]} columns")
        print(f"Columns: {list(self.df.columns)}")
        return self

    def plot_dashboard(
        self,
        date_col: Optional[str] = None,
        value_cols: Optional[List[str]] = None,
        category_col: Optional[str] = None,
        title: str = "Data Dashboard",
        save_path: Optional[str] = None
    ) -> None:
        """
        Create 4-chart dashboard.

        Args:
            date_col: Column for time series plot. Auto-detected if None.
            value_cols: List of numeric columns to plot. Auto-picks first 3 if None.
            category_col: Column for bar/pie charts. Auto-picks first categorical if None.
            title: Main figure title
            save_path: If provided, saves PNG to this path
        """
        if self.df is None:
            raise ValueError("Call load_data() first")

        # Auto-detect columns if not provided
        if date_col is None:
            date_cols = self.df.select_dtypes(include=['datetime64', 'object']).columns
            for col in date_cols:
                try:
                    pd.to_datetime(self.df[col])
                    date_col = col
                    self.df[date_col] = pd.to_datetime(self.df[date_col])
                    break
                except:
                    continue

        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if value_cols is None:
            value_cols = numeric_cols[:3]
        else:
            value_cols = [c for c in value_cols if c in numeric_cols]

        cat_cols = self.df.select_dtypes(include=['object', 'category']).columns.tolist()
        if category_col is None and cat_cols:
            category_col = cat_cols[0]

        if len(value_cols) < 1:
            raise ValueError("Need at least 1 numeric column to plot")

        # Create figure with GridSpec for better layout control
        fig =Here’s a clean `137_matplotlib_dashboard.py` that loads a CSV and plots 4 different charts in one figure. It handles dates, groupby, and saves the dashboard as PNG. Easy to adapt to your columns.

### **137_matplotlib_dashboard.py**
```python
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
from typing import Optional, Dict, Any
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Use a clean style
plt.style.use('seaborn-v0_8-whitegrid')

class CSVDashboard:
    """Plot 4 charts from CSV in a 2x2 matplotlib figure."""

    def __init__(self, csv_path: str, figsize=(16, 10)):
        self.csv_path = Path(csv_path)
        self.df: Optional[pd.DataFrame] = None
        self.figsize = figsize
        self.fig, self.axes = plt.subplots(2, 2, figsize=figsize)
        self.fig.suptitle(f"Dashboard: {self.csv_path.name}", fontsize=16, weight="bold")

    def load(self, date_col: Optional[str] = None, **read_csv_kwargs) -> "CSVDashboard":
        """Load CSV and parse dates if date_col specified."""
        try:
            self.df = pd.read_csv(self.csv_path, **read_csv_kwargs)
            if date_col and date_col in self.df.columns:
                self.df[date_col] = pd.to_datetime(self.df[date_col], errors="coerce")
                self.df = self.df.sort_values(date_col)
            logger.info(f"Loaded {self.df.shape[0]} rows from {self.csv_path.name}")
        except Exception as e:
            logger.error(f"Failed to load CSV: {e}")
            raise
        return self

    def plot_line_time_series(
        self,
        date_col: str,
        value_col: str,
        title: str = "Time Series",
        agg: str = "sum",
        ax=None
    ) -> "CSVDashboard":
        """Top-left: Line chart of value over time."""
        ax = ax or self.axes[0, 0]
        if date_col not in self.df.columns or value_col not in self.df.columns:
            ax.text(0.5, 0.5, f"Missing {date_col} or {value_col}", ha="center")
            return self

        df_clean = self.df.dropna(subset=[date_col, value_col])
        ts = df_clean.groupby(pd.Grouper(key=date_col, freq="D"))[value_col].agg(agg)

        ax.plot(ts.index, ts.values, marker="o", linewidth=2, markersize=3)
        ax.set_title(title, fontsize=12, weight="bold")
        ax.set_xlabel(date_col)
        ax.set_ylabel(f"{value_col} ({agg})")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, alpha=0.3)
        return self

    def plot_bar_category(
        self,
        category_col: str,
        value_col: str,
        title: str = "Top Categories",
        agg: str = "sum",
        top_n: int = 10,
        ax=None
    ) -> "CSVDashboard":
        """Top-right: Bar chart of top N categories by value."""
        ax = ax or self.axes[0, 1]
        if category_col not in self.df.columns or value_col not in self.df.columns:
            ax.text(0.5, 0.5, f"Missing {category_col} or {value_col}", ha="center")
            return self

        df_clean = self.df.dropna(subset=[category_col, value_col])
        data = df_clean.groupby(category_col)[value_col].agg(agg).nlargest(top_n)

        bars = ax.bar(range(len(data)), data.values, color="steelblue")
        ax.set_title(title, fontsize=12, weight="bold")
        ax.set_xlabel(category_col)
        ax.set_ylabel(f"{value_col} ({agg})")
        ax.set_xticks(range(len(data)))
        ax.set_xticklabels(data.index, rotation=45, ha="right")

        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                    f"{height:,.0f}", ha="center", va="bottom", fontsize=8)
        return self

    def plot_histogram(
        self,
        value_col: str,
        title: str = "Distribution",
        bins: int = 30,
        ax=None
    ) -> "CSVDashboard":
        """Bottom-left: Histogram of a numeric column."""
        ax = ax or self.axes[1, 0]
        if value_col not in self.df.columns:
            ax.text(0.5, 0.5, f"Missing {value_col}", ha="center")
            return self

        data = self.df[value_col].dropna()
        if not pd.api.types.is_numeric_dtype(data):
            ax.text(0.5, 0.5, f"{value_col} not numeric", ha="center")
            return self

        ax.hist(data, bins=bins, color="darkorange", edgecolor="black", alpha=0.7)
        ax.axvline(data.mean(), color="red", linestyle="--", linewidth=2, label=f"Mean: {data.mean():.2f}")
        ax.axvline(data.median(), color="green", linestyle="--", linewidth=2, label=f"Median: {data.median():.2f}")
        ax.set_title(title, fontsize=12, weight="bold")
        ax.set_xlabel(value_col)
        ax.set_ylabel("Frequency")
        ax.legend()
        return self

    def plot_pie_category(
        self,
        category_col: str,
        title: str = "Category Share",
        value_col: Optional[str] = None,
        top_n: int = 6,
        ax=None
    ) -> "CSVDashboard":
        """Bottom-right: Pie chart of category counts or sums."""
        ax = ax or self.axes[1, 1]
        if category_col not in self.df.columns:
            ax.text(0.5, 0.5, f"Missing {category_col}", ha="center")
            return self

        if value_col and value_col in self.df.columns:
            data = self.df.groupby(category_col)[value_col].sum().nlargest(top_n)
            ylabel = f"Sum of {value_col}"
        else:
            data = self.df[category_col].value_counts().nlargest(top_n)
            ylabel = "Count"

        # Group rest into "Other"
        if len(self.df[category_col].unique()) > top_n:
            other_sum = self.df[~self.df[category_col].isin(data.index)][value_col].sum() if value_col else \
                        self.df[category_col].value_counts().sum() - data.sum()
            if other_sum > 0:
                data["Other"] = other_sum

        wedges, texts, autotexts = ax.pie(
            data.values,
            labels=data.index,
            autopct="%1.1f%%",
            startangle=90,
            textprops={"fontsize": 9}
        )
        ax.set_title(f"{title}\n{ylabel}", fontsize=12, weight="bold")
        return self

    def save(self, output_path: str = "dashboard.png", dpi: int = 150, **savefig_kwargs):
        """Save figure to file."""
        self.fig.tight_layout(rect=[0, 0, 1, 0.96]) # Make room for suptitle
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(output_path, dpi=dpi, **savefig_kwargs)
        logger.info(f"Saved dashboard to {output_path}")
        plt.close(self.fig)

    def show(self):
        """Display figure interactively."""
        self.fig.tight_layout(rect=[0, 0, 1, 0.96])
        plt.show()

if __name__ == "__main__":
    # Example: sales.csv with columns: order_date, category, sales, quantity, region

    dashboard = CSVDashboard("sales.csv", figsize=(16, 10))

    (
        dashboard.load(date_col="order_date")
       .plot_line_time_series(
            date_col="order_date",
            value_col="sales",
            title="Daily Sales Trend",
            agg="sum"
        )
       .plot_bar_category(
            category_col="category",
            value_col="sales",
            title="Top 10 Categories by Revenue",
            agg="sum",
            top_n=10
        )
       .plot_histogram(
            value_col="sales",
            title="Sales Amount Distribution",
            bins=40
        )
       .plot_pie_category(
            category_col="region",
            value_col="sales",
            title="Revenue Share by Region",
            top_n=5
        )
       .save("sales_dashboard.png", dpi=200)
    )

    # To display instead of save, use:
    # dashboard.show()