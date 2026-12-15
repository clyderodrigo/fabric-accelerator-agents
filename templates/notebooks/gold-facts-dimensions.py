# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {"name": "synapse_pyspark"}
# META }

# CELL ********************

# Gold-Facts-Dimensions: builds dimension and fact tables with the SQL stored in ControlLibrary (gold_tables).
# gold_tables = [{"name":"dim_item","type":"dim","dependsOn":[],"sql":"SELECT ..."}]
# SQL reads the source tables by plain name (for example MITMAS). The calendar dimension is built here.
import json
from pyspark.sql import functions as F

lib = notebookutils.variableLibrary.getLibrary("ControlLibrary")
schema = lib.schema_name
specs = json.loads(lib.gold_tables)
silver = f"abfss://{lib.ws_ap_id}@onelake.dfs.fabric.microsoft.com/{lib.silver_lh_id}/Tables/{schema}"
gold = f"abfss://{lib.ws_ap_id}@onelake.dfs.fabric.microsoft.com/{lib.gold_lh_id}/Tables/{schema}"

# 1) Expose the source tables as temp views.
source_tables = json.loads(lib.source_tables)  # ["MITMAS","MWOHED"]
if lib.source_mode == "silver":  # medallion
    for n in source_tables:
        spark.read.format("delta").load(f"{silver}/{n}").createOrReplaceTempView(n)
else:  # lite: read the M3Replica SQL database directly
    token = notebookutils.credentials.getToken("https://database.windows.net/")
    url = f"jdbc:sqlserver://{lib.source_server};database={lib.source_db};encrypt=true"
    for n in source_tables:
        (spark.read.format("jdbc").option("url", url).option("dbtable", f"{schema}.{n}")
            .option("accessToken", token).load().createOrReplaceTempView(n))

# 2) Calendar dimension 2000-2050.
cal = (spark.sql("SELECT explode(sequence(to_date('2000-01-01'), to_date('2050-12-31'), interval 1 day)) AS Date")
       .withColumn("DateKey", F.date_format("Date", "yyyyMMdd").cast("int"))
       .withColumn("Year", F.year("Date")).withColumn("Quarter", F.quarter("Date"))
       .withColumn("Month", F.month("Date")).withColumn("MonthName", F.date_format("Date", "MMMM"))
       .withColumn("Week", F.weekofyear("Date")).withColumn("DayOfWeek", F.date_format("Date", "EEEE")))
cal.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{gold}/dim_calendar")

# 3) Build the tables in dependency order.
done, pending = set(), list(specs)
while pending:
    ready = [s for s in pending if set(s.get("dependsOn", [])) <= done]
    if not ready:
        raise Exception("Circular or missing dependsOn: " + str([s["name"] for s in pending]))
    for s in ready:
        df = spark.sql(s["sql"])
        df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{gold}/{s['name']}")
        spark.read.format("delta").load(f"{gold}/{s['name']}").createOrReplaceTempView(s["name"])
        print(f"gold {s['name']}: {df.count()} rows")
        done.add(s["name"]); pending.remove(s)
