#!/usr/bin/env graalpy
# ^ must run with graalpy, not CPython
import sys
import os

# GraalPy polyglot imports: import java classes like Python modules
try:
    import java
    import polyglot
except ImportError:
    print("ERROR: Run this with graalpy, not python3")
    print("Install: https://www.graalvm.org/python/")
    sys.exit(1)

def demo_java_stdlib():
    """Call Java stdlib: BigInteger, ArrayList, regex."""
    print("=== Java stdlib ===")
    BigInteger = java.type("java.math.BigInteger")
    ArrayList = java.type("java.util.ArrayList")
    Pattern = java.type("java.util.regex.Pattern")

    # BigInteger: exact arithmetic, no Python int limit
    a = BigInteger("123456789012345678901234567890")
    b = BigInteger("987654321098765432109876543210")
    c = a.multiply(b)
    print(f"BigInteger: {a} * {b} = {c}")
    print(f"Type: {type(c)}") # <class 'java.math.BigInteger'>

    # ArrayList: zero-copy list, pass to Java APIs
    lst = ArrayList()
    for i in range(5):
        lst.add(f"item_{i}")
    print(f"ArrayList: {lst}, size={lst.size()}")

    # Regex: Java Pattern/Matcher
    pat = Pattern.compile(r"(\w+)=(\d+)")
    matcher = pat.matcher("foo=123 bar=456")
    while matcher.find():
        print(f"Regex: {matcher.group(1)} -> {matcher.group(2)}")

def demo_maven_scala():
    """Load Maven jars on the fly, call Scala/Java libs. Example: Apache Commons Math."""
    print("\n=== Maven: Apache Commons Math ===")
    # Add Maven deps at runtime. GraalPy downloads from Maven Central.
    polyglot.eval(language="java", string="""
        @Grab(group='org.apache.commons', module='commons-math3', version='3.6.1')
        import org.apache.commons.math3.stat.descriptive.DescriptiveStatistics;
    """)

    DescriptiveStatistics = java.type("org.apache.commons.math3.stat.descriptive.DescriptiveStatistics")
    stats = DescriptiveStatistics()
    data = [1.2, 3.4, 5.6, 7.8, 9.0, 2.2, 4.4]
    for x in data:
        stats.addValue(x)

    print(f"Mean: {stats.getMean():.3f}")
    print(f"Std: {stats.getStandardDeviation():.3f}")
    print(f"95th: {stats.getPercentile(95):.3f}")
    # All computed in JVM, no data copy. stats object lives in Java heap.

def demo_spark_embedded():
    """Run Spark locally via PySpark, but call Scala DataFrame API directly."""
    print("\n=== Spark via PySpark + polyglot ===")
    try:
        # PySpark brings Spark jars. We can also grab them directly.
        import findspark
        findspark.init()
        from pyspark.sql import SparkSession
    except:
        print("Skipping Spark demo: pip install pyspark findspark")
        return

    spark = SparkSession.builder.master("local[2]").appName("graalpy").getOrCreate()
    df = spark.createDataFrame([(1, "a"), (2, "b"), (3, "c")], ["id", "val"])

    # Normal PySpark
    df.show()

    # Drop to Scala: get underlying Dataset and call Scala methods
    jdf = df._jdf # Java/Scala Dataset object
    print("Scala class:", jdf.getClass().getName()) # org.apache.spark.sql.Dataset
    print("Num partitions:", jdf.rdd().getNumPartitions())

    # Call Scala API not exposed in Python: explain with codegen
    print("Physical plan:")
    print(jdf.queryExecution().sparkPlan().toString())
    spark.stop()

def demo_zero_copy_array():
    """Pass NumPy array to Java without copy."""
    print("\n=== Zero-copy NumPy -> Java ===")
    import numpy as np

    # GraalPy NumPy is backed by Java arrays, so zero-copy to Java
    arr = np.array([1.5, 2.5, 3.5, 4.5], dtype=np.float64)
    print(f"NumPy: {arr}, type={type(arr)}")

    # Cast to Java double[]
    jarr = arr.__array_interface__["data"][0] # not needed, GraalPy does it
    # Direct use: pass to java.util.Arrays
    Arrays = java.type("java.util.Arrays")
    print(f"Java Arrays.toString: {Arrays.toString(arr)}") # no copy

    # Sum in Java
    DoubleStream = java.type("java.util.stream.DoubleStream")
    sum_val = DoubleStream.of(arr).sum()
    print(f"Java DoubleStream sum: {sum_val}")

def demo_scala_object():
    """Call Scala companion object. Example: custom Scala lib."""
    print("\n=== Scala interop ===")
    # Compile this Scala with: scalac -d. MyLib.scala
    # object MyLib { def sq(x: Int): Int = x * x }
    # For demo we use Scala stdlib
    ScalaMath = java.type("scala.math.BigInt")
    x = ScalaMath.apply("12345678901234567890")
    y = x.multiply(x)
    print(f"Scala BigInt: {x} ^ 2 = {y}")

def main():
    print("GraalPy:", sys.implementation.name, sys.version)
    print("Java:", java.type("java.lang.System").getProperty("java.version"))
    demo_java_stdlib()
    demo_maven_scala()
    demo_zero_copy_array()
    demo_scala_object()
    demo_spark_embedded()

if __name__ == "__main__":
    main()