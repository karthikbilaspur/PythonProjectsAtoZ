"""
168_spark_data_process.py
PySpark job to process 1GB+ CSV: read -> clean -> aggregate -> write parquet
Run: spark-submit \
  --master local[4] \
  --driver-memory 4g \
  --executor-memory 4g \
  168_spark_data_process.py /path/input.csv /path/output.parquet

For cluster: --master yarn --num-executors 10 --executor-cores 4
pip install pyspark
"""
import sys
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, TimestampType
from pyspark.sql.functions import col, to_timestamp, window, approx_count_distinct

# ==================== SPARK SESSION ====================
def get_spark(app_name="CSV-ETL-1GB") -> SparkSession:
    return (
        SparkSession.builder
       .appName(app_name)
       .config("spark.sql.adaptive.enabled", "true") # AQE: coalesce shuffle partitions
       .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
       .config("spark.sql.adaptive.skewJoin.enabled", "true")
       .config("spark.sql.shuffle.partitions", "200") # default, AQE will reduce
       .config("spark.sql.parquet.compression.codec", "snappy")
       .getOrCreate()
    )

# ==================== SCHEMA ====================
# Define schema upfront. Avoids full file scan for inferSchema on 1GB+
def get_schema() -> StructType:
    return StructType([
        StructField("event_time", StringType(), True), # will cast later
        StructField("user_id", StringType(), True),
        StructField("product_id", StringType(), True),
        StructField("category", StringType(), True),
        StructField("price", DoubleType(), True),
        StructField("qty", DoubleType(), True),
        StructField("country", StringType(), True),
    ])

# ==================== EXTRACT ====================
def read_csv(spark: SparkSession, path: str) -> DataFrame:
    """Read 1GB+ CSV with schema. Partitioned reads = parallel."""
    print(f"Reading {path}")
    df = (
        spark.read
       .option("header", "true")
       .option("mode", "DROPMALFORMED") # skip bad rows vs fail job
       .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
       .schema(get_schema())
       .csv(path)
    )
    return df

# ==================== TRANSFORM ====================
def clean(df: DataFrame) -> DataFrame:
    """Drop nulls, cast, dedupe, add columns"""
    df_clean = (
        df
       .filter(col("user_id").isNotNull() & col("price").isNotNull() & (col("price") > 0))
       .withColumn("event_ts", to_timestamp("event_time", "yyyy-MM-dd HH:mm:ss"))
       .withColumn("revenue", col("price") * col("qty"))
       .dropDuplicates(["user_id", "event_ts", "product_id"]) # exact dupes
    )
    return df_clean

def aggregate(df: DataFrame) -> DataFrame:
    """
    Business aggregates. Examples: revenue by category+hour, top users, DAU
    """
    # 1. Revenue per category per hour
    by_cat_hour = (
        df.groupBy(
            window("event_ts", "1 hour").alias("hour"),
            "category"
        )
       .agg(
            F.sum("revenue").alias("revenue"),
            F.count("*").alias("events"),
            approx_count_distinct("user_id").alias("unique_users") # HLL, fast for large
        )
       .select(
            col("hour.start").alias("hour"),
            "category", "revenue", "events", "unique_users"
        )
    )

    # 2. Top 100 users by revenue
    top_users = (
        df.groupBy("user_id")
       .agg(F.sum("revenue").alias("total_revenue"))
       .orderBy(F.desc("total_revenue"))
       .limit(100)
    )

    # 3. Daily active users by country
    dau = (
        df.withColumn("date", F.to_date("event_ts"))
       .groupBy("date", "country")
       .agg(approx_count_distinct("user_id").alias("dau"))
    )

    return by_cat_hour, top_users, dau

# ==================== LOAD ====================
def write_parquet(df: DataFrame, path: str, partition_by: list = None):
    """Write parquet. Partitioning = faster downstream queries."""
    print(f"Writing to {path}")
    writer = df.repartition(10).write.mode("overwrite") # coalesce to ~10 files, not 200
    if partition_by:
        writer = writer.partitionBy(*partition_by)
    writer.parquet(path)

# ==================== DATA QUALITY ====================
def run_dq_checks(df: DataFrame):
    """Fail job if basic checks fail"""
    total = df.count()
    null_users = df.filter(col("user_id").isNull()).count()
    neg_rev = df.filter(col("revenue") < 0).count()

    print(f"DQ: total={total}, null_users={null_users}, neg_revenue={neg_rev}")
    assert total > 0, "No rows after clean"
    assert null_users == 0, "Null user_id found"
    assert neg_rev == 0, "Negative revenue found"

# ==================== MAIN ====================
def main(input_path: str, output_path: str):
    spark = get_spark()
    spark.sparkContext.setLogLevel("WARN") # less noise

    try:
        # ETL
        raw = read_csv(spark, input_path)
        print(f"Raw schema:")
        raw.printSchema()
        print(f"Partitions: {raw.rdd.getNumPartitions()}") # should be >1 for 1GB

        clean_df = clean(raw)
        clean_df.cache() # reuse for multiple aggs
        clean_df.count() # materialize cache, trigger read

        run_dq_checks(clean_df)

        by_cat_hour, top_users, dau = aggregate(clean_df)

        # Write 3 output datasets
        write_parquet(by_cat_hour, f"{output_path}/by_cat_hour", partition_by=["category"])
        write_parquet(top_users, f"{output_path}/top_users")
        write_parquet(dau, f"{output_path}/dau", partition_by=["date"])

        print("Job success")
    finally:
        spark.stop()

if __name__ == "__main__":
    if len(sys.argv)!= 3:
        print("Usage: spark-submit 168_spark_data_process.py <input.csv> <output_dir>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])