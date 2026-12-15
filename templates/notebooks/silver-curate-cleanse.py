# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {"name": "synapse_pyspark"}
# META }

# CELL ********************

# Silver-Curate-Cleanse: technical cleansing only (trim text, yyyymmdd ints to dates, drop exact duplicates).
# All settings come from the ControlLibrary variable library. Do not hardcode names here.
import json
from pyspark.sql import functions as F

lib = notebookutils.variableLibrary.getLibrary("ControlLibrary")
tables = json.loads(lib.silver_tables)  # [{"table":"MITMAS","dateColumns":["MMRGDT"]}]
schema = lib.schema_name
bronze = f"abfss://{lib.ws_de_id}@onelake.dfs.fabric.microsoft.com/{lib.bronze_lh_id}/Tables/{schema}"
silver = f"abfss://{lib.ws_ap_id}@onelake.dfs.fabric.microsoft.com/{lib.silver_lh_id}/Tables/{schema}"

for t in tables:
    name = t["table"]
    df = spark.read.format("delta").load(f"{bronze}/{name}")
    for field in df.schema.fields:
        if field.dataType.simpleString() == "string":
            df = df.withColumn(field.name, F.trim(F.col(field.name)))
    for c in t.get("dateColumns", []):
        df = df.withColumn(c, F.when(F.col(c) > 0, F.to_date(F.col(c).cast("string"), "yyyyMMdd")))
    df = df.dropDuplicates().withColumn("_silver_loaded_at", F.current_timestamp())
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{silver}/{name}")
    print(f"silver {name}: {df.count()} rows")
