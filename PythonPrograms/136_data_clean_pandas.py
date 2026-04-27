import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

class DataCleaner:
    """Pipeline to clean messy CSVs with pandas: fillna, groupby, dedupe, typing."""

    def __init__(self, csv_path: Union[str, Path]):
        self.csv_path = Path(csv_path)
        self.df: Optional[pd.DataFrame] = None
        self.report: Dict[str, Any] = {"steps": []}

    def load(self, **read_csv_kwargs) -> "DataCleaner":
        """Load CSV. Pass any pandas.read_csv kwargs like sep, encoding, dtype."""
        try:
            self.df = pd.read_csv(self.csv_path, **read_csv_kwargs)
            self.report["initial_shape"] = self.df.shape
            self.report["initial_columns"] = list(self.df.columns)
            logger.info(f"Loaded {self.df.shape[0]} rows, {self.df.shape[1]} cols from {self.csv_path.name}")
            self._log_step("load", f"Loaded {self.df.shape}")
        except Exception as e:
            logger.error(f"Failed to load CSV: {e}")
            raise
        return self

    def strip_whitespace(self, columns: Optional[List[str]] = None) -> "DataCleaner":
        """Strip leading/trailing whitespace from string columns."""
        cols = columns or self.df.select_dtypes(include=["object"]).columns
        for col in cols:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(str).str.strip()
                self.df[col].replace({"": np.nan, "nan": np.nan, "None": np.nan}, inplace=True)
        self._log_step("strip_whitespace", f"Cleaned {len(cols)} string columns")
        return self

    def fix_types(self, type_map: Dict[str, str]) -> "DataCleaner":
        """Cast columns to correct types. Example: {'age': 'Int64', 'date': 'datetime64[ns]'}"""
        for col, dtype in type_map.items():
            if col not in self.df.columns:
                logger.warning(f"Column {col} not found for type casting")
                continue
            try:
                if dtype.startswith("datetime"):
                    self.df[col] = pd.to_datetime(self.df[col], errors="coerce")
                elif dtype == "category":
                    self.df[col] = self.df[col].astype("category")
                else:
                    self.df[col] = self.df[col].astype(dtype)
                logger.debug(f"Cast {col} to {dtype}")
            except Exception as e:
                logger.error(f"Failed to cast {col} to {dtype}: {e}")
        self._log_step("fix_types", f"Cast {len(type_map)} columns")
        return self

    def handle_missing(
        self,
        fillna_map: Optional[Dict[str, Any]] = None,
        drop_threshold: float = 0.9,
        ffill_cols: Optional[List[str]] = None,
        bfill_cols: Optional[List[str]] = None
    ) -> "DataCleaner":
        """
        Handle NaNs with multiple strategies.
        fillna_map: {'col': 0, 'name': 'Unknown'} fills specific values
        drop_threshold: Drop columns with >90% missing by default
        ffill_cols/bfill_cols: Forward/back fill for time series data
        """
        # 1. Drop columns that are mostly empty
        thresh = int(len(self.df) * (1 - drop_threshold))
        cols_before = set(self.df.columns)
        self.df.dropna(axis=1, thresh=thresh, inplace=True)
        dropped_cols = cols_before - set(self.df.columns)
        if dropped_cols:
            logger.info(f"Dropped mostly-empty columns: {dropped_cols}")

        # 2. Forward/back fill where specified
        if ffill_cols:
            self.df[ffill_cols] = self.df[ffill_cols].ffill()
        if bfill_cols:
            self.df[bfill_cols] = self.df[bfill_cols].bfill()

        # 3. Fill specific values
        if fillna_map:
            for col, val in fillna_map.items():
                if col in self.df.columns:
                    na_count = self.df[col].isna().sum()
                    self.df[col].fillna(val, inplace=True)
                    logger.debug(f"Filled {na_count} NaNs in {col} with {val}")

        # 4. Fill numeric with median, categorical with mode for remaining
        for col in self.df.columns:
            if self.df[col].isna().any():
                if pd.api.types.is_numeric_dtype(self.df[col]):
                    median = self.df[col].median()
                    self.df[col].fillna(median, inplace=True)
                    logger.debug(f"Filled {col} NaNs with median {median}")
                else:
                    mode = self.df[col].mode()
                    if not mode.empty:
                        self.df[col].fillna(mode[0], inplace=True)
                        logger.debug(f"Filled {col} NaNs with mode {mode[0]}")

        self._log_step("handle_missing", f"NaNs remaining: {self.df.isna().sum().sum()}")
        return self

    def remove_duplicates(self, subset: Optional[List[str]] = None, keep: str = "first") -> "DataCleaner":
        """Drop duplicate rows. Use subset to check only specific columns."""
        before = len(self.df)
        self.df.drop_duplicates(subset=subset, keep=keep, inplace=True)
        after = len(self.df)
        self._log_step("remove_duplicates", f"Removed {before - after} duplicate rows")
        return self

    def remove_outliers_iqr(self, columns: List[str], factor: float = 1.5) -> "DataCleaner":
        """Remove outliers using IQR method: outside Q1 - factor*IQR or Q3 + factor*IQR"""
        initial_len = len(self.df)
        for col in columns:
            if col not in self.df.columns or not pd.api.types.is_numeric_dtype(self.df[col]):
                continue
            q1 = self.df[col].quantile(0.25)
            q3 = self.df[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - factor * iqr
            upper = q3 + factor * iqr
            self.df = self.df[(self.df[col] >= lower) & (self.df[col] <= upper)]
        removed = initial_len - len(self.df)
        self._log_step("remove_outliers", f"Removed {removed} outlier rows from {columns}")
        return self

    def groupby_aggregate(
        self,
        by: Union[str, List[str]],
        agg_map: Dict[str, Union[str, List[str]]]
    ) -> pd.DataFrame:
        """
        Group by columns and aggregate. Returns new DataFrame, doesn't modify self.df.
        Example: agg_map={'sales': 'sum', 'price': ['mean', 'max'], 'id': 'count'}
        """
        try:
            grouped = self.df.groupby(by).agg(agg_map).reset_index()
            # Flatten multi-index columns: ('price', 'mean') -> 'price_mean'
            if isinstance(grouped.columns, pd.MultiIndex):
                grouped.columns = [
                    "_".join(col).strip("_") if col[1] else col[0]
                    for col in grouped.columns.values
                ]
            self._log_step("groupby_aggregate", f"Grouped by {by}, shape {grouped.shape}")
            return grouped
        except Exception as e:
            logger.error(f"Groupby failed: {e}")
            raise

    def save(self, output_path: Union[str, Path], **to_csv_kwargs) -> "DataCleaner":
        """Save cleaned CSV."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(output_path, index=False, **to_csv_kwargs)
        self.report["final_shape"] = self.df.shape
        logger.info(f"Saved cleaned CSV to {output_path} with shape {self.df.shape}")
        self._log_step("save", f"Saved to {output_path.name}")
        return self

    def _log_step(self, name: str, detail: str):
        self.report["steps"].append({"step": name, "detail": detail, "shape": self.df.shape})

    def get_report(self) -> Dict[str, Any]:
        """Return summary of all cleaning steps."""
        return self.report

if __name__ == "__main__":
    # Example pipeline for a messy sales CSV
    cleaner = DataCleaner("messy_sales.csv")

    cleaned_df = (
        cleaner.load(encoding="utf-8", low_memory=False)
       .strip_whitespace()
       .fix_types({
            "order_date": "datetime64[ns]",
            "quantity": "Int64",
            "price": "float64",
            "customer_id": "Int64",
            "category": "category"
        })
       .handle_missing(
            fillna_map={"category": "Unknown", "region": "Unknown"},
            ffill_cols=["region"], # If region missing, use previous row's region
            drop_threshold=0.95 # Drop cols with >95% missing
        )
       .remove_duplicates(subset=["order_id"]) # Keep first order_id
       .remove_outliers_iqr(columns=["price", "quantity"], factor=3.0) # Keep 3*IQR
    ).df

    # Save cleaned version
    cleaner.save("cleaned_sales.csv")

    # Do groupby analysis on cleaned data
    monthly_sales = cleaner.groupby_aggregate(
        by=[pd.Grouper(key="order_date", freq="M"), "category"],
        agg_map={
            "price": ["sum", "mean"],
            "quantity": "sum",
            "order_id": "nunique"
        }
    )
    monthly_sales.to_csv("monthly_sales_by_category.csv", index=False)

    # Print report
    import json
    print("\n=== Cleaning Report ===")
    print(json.dumps(cleaner.get_report(), indent=2, default=str))