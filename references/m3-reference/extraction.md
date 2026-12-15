# The Infor M3 Extraction Guide

Source: https://summit-bi.com/resources/m3-reference/extract · Verified September 2026

How to get Infor M3 data into a Databricks lakehouse in 2026: the Data Lake path that multi-tenant CloudSuite makes mandatory, the variation metadata landed objects carry, incremental loads that honour deletes, when to land raw tables versus call MI APIs, and where maintenance work orders fit. The source states that vendor behaviour is current to the verification date and should be checked against current Infor and Databricks documentation before you build.

## Contents

- [M3 → lakehouse landscape (2026)](#m3--lakehouse-landscape-2026)
- [The Infor Data Lake](#the-infor-data-lake)
- [Compass (Data Lake SQL)](#compass-data-lake-sql)
- [Landing in Databricks](#landing-in-databricks)
- [Incremental & deletes](#incremental--deletes)
- [Tables vs MI APIs](#tables-vs-mi-apis)
- [Maintenance work orders](#maintenance-work-orders)

## M3 → lakehouse landscape (2026)

Start with which M3 you have, because it decides everything. **Multi-tenant CloudSuite M3 has no direct database access.** You cannot point a JDBC driver or a replication tool at the operational database. The supported path is the **Infor Data Lake** (part of Infor Data Fabric). M3 publishes its data there continuously, close to real time, and pipelines read from there.

On-premises and single-tenant M3 BE installations have direct database access. Replicating the operational database to a mirrored reporting copy is a common pattern. In that landscape the Data Lake mechanics below do not apply, but the [quirks guide](quirks.md) still does.

| Landscape | Direct DB access | Extraction path | Freshness |
|---|---|---|---|
| Multi-tenant CloudSuite M3 | No | Infor Data Lake (Data Fabric) | Continuous, close to real time |
| On-prem / single-tenant M3 BE | Yes | Direct DB replication (mirrored reporting DBs are common) | Depends on your replication |

## The Infor Data Lake

M3 publishes **table-shaped data objects** to the Data Lake. The objects keep the plain table names, so `MITBAL` lands as `MITBAL`, but their payload properties depend on the published object. The reference preserves M3's prefixed physical catalog. Before running its generated SQL, inspect the object schema and Data Catalog metadata, then either use a prefixed physical source or normalize landed properties to the prefixed names.

Check early: **publication is opt-in per table.** M3 does not push its whole schema to the Data Lake. An administrator selects tables for publishing through the [Data Lake Publisher](https://docs.infor.com/m3core/latest/en-us/useradminlib_cloud/m3cecoreag_cloud/zzc1562840394086.html) (under the `M3-DLSubscriptionAdmin` role). That creates the Event Hub subscriptions that stream those tables' database events to Data Fabric. History from before a table was subscribed does not arrive on its own. It comes through a separate initial-load step. A table documented here may not be in your lake yet, and back-loading it is a distinct task.

Data Catalog configuration identifies payload paths for record identity and variation, plus the paths and values that signal delete and archive state. These keys are not guaranteed payload columns. Resolve them per object and expose normalized aliases before using the examples. Variation is how the Data Lake represents change over time. Every update to a record produces a new variation rather than overwriting the old one. See [incremental & deletes](#incremental--deletes) and the [quirks guide](quirks.md#11-data-lake-variations).

## Compass (Data Lake SQL)

**Compass** is the Data Lake's SQL query platform. It is Athena-based and has a JDBC driver, so you can query landed M3 objects with ordinary SQL from tools and pipelines.

Whether Compass does the variation handling for you depends on the object's [query processing mode](https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/vpn1631199571417.html):

- **Analytical mode:** a Compass query returns the current, non-deleted and non-archived state of each record (`ACTIVE` records at their highest variation). Variation handling is done for you.
- **[Transactional mode](https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/fgd5690331933683.html):** no record-level deduplication. Every ingested version of a record comes back as its own row. Dedup has to happen in your query or downstream.

The mode is set [per data object on the Mode Configuration panel](https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/dxi5650745834563.html). The switch's *off* state is transactional. Check your objects' modes before relying on Compass current-state semantics. Either way, the dedup-before-analytics MERGE pattern below keeps bronze correct.

To read history, deletes or archived rows, use the table function:

```
infor.include('<table>', 'ACTIVE, DELETED, ARCHIVED', 'AllVariations|HighestVariation')
```

It chooses which record states to include and whether you want every variation or only the highest. These record-state controls are a separate axis from the query processing mode. `infor.include(...)` chooses which record states and variations you ask for. The mode governs whether the conversion deduplicates at all. Compass is therefore both the convenient current-state read (in analytical mode) and the escape hatch for change-history extracts.

## Landing in Databricks

As of the last verification there is **no first-party connector that lands Infor Data Lake / M3 data in Databricks.**

- Infor's first-party streaming path, [Data Fabric Stream Pipelines](https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/qff1678808808540.html), delivers to supported database destinations: Snowflake, PostgreSQL and SQL Server on Infor's list. Databricks is not on it.
- Infor's Databricks integration to date is [Infor Nexus network data shared over Delta Sharing](https://www.databricks.com/blog/infor-nexus-databricks-data-intelligent-future-supply-chains) (announced June 2025). That is supply-chain network data, not M3 ERP tables.

So landing M3 in Databricks means wiring one of these paths, ranked by how often they are the right answer:

- **(a) Scheduled Compass JDBC pulls** into bronze Delta tables. The simplest to operate and the usual starting point.
- **(b) Data Lake APIs** into cloud object storage, then Auto Loader into bronze. More moving parts, better for near-real-time needs. Stream Pipelines is a separate route to Infor's documented database destinations (SQL Server, PostgreSQL). It is not the object-storage landing step. Two things to know before architecting around it:
  - It is an add-on licence to Data Fabric, a separate SKU to obtain rather than a feature to switch on.
  - Per the Data Lake Publisher documentation, an active pipeline routes published data directly to its destination *before* it is stored in the Data Lake. It is a route ahead of the lake, not a read from it.
- **(c) Partner connectors.** Third-party tools that package the same plumbing. Evaluate against your estate rather than assuming coverage.

Whichever path you take, expose the landed objects as a **bronze** schema under Unity Catalog, the raw source-aligned layer you build silver and gold on. The `<catalog>.<schema>` placeholders in the boilerplate SQL point at that bronze layer.

## Incremental & deletes

Two watermark options:

1. **For landed Data Lake objects, the variation metadata is authoritative.** Dedup on the primary key keeping the highest variation, and honour the delete indicator so removed records actually leave bronze.
2. **In-table `LMDT` + `CHNO` is the fallback.** These are the change date and change number every M3 table carries (see [quirks section 8](quirks.md#8-audit-columns)). Use them for loads that do not carry the metadata columns. The audit columns cannot signal deletes, which is the main reason the variation metadata wins when you have it.

The safe load is two steps: dedup each incoming batch to one row per primary key (highest variation), then `MERGE` into bronze. Translate the delete indicator into a physical `DELETE` and everything else into an upsert. An archive indicator is retained as source state unless a separately chosen retention policy says otherwise.

> **Note:** three parameters are not filled in the skeleton: `<catalog>`, `<schema>`, `<staging_schema>`.

```sql
-- Incremental upsert from a staged Data Lake batch into a bronze Delta table.
-- Resolve each object's Data Catalog paths and indicator values first, then
-- alias the payload properties to variation_number and is_deleted; retain any
-- normalized archive marker as payload for a separately chosen retention policy.
-- Watermark hierarchy: normalized variation metadata is authoritative; in-table
-- LMDT + CHNO is the fallback when metadata is unavailable. Dedup on the
-- primary key keeping the highest variation, then honor physical deletes.
MERGE INTO <catalog>.<schema>.MITBAL AS tgt
USING (
  SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (
      PARTITION BY MBCONO, MBWHLO, MBITNO
      ORDER BY variation_number DESC
    ) AS rn
    FROM <catalog>.<staging_schema>.MITBAL
  ) WHERE rn = 1
) AS src
ON  tgt.MBCONO = src.MBCONO
AND tgt.MBWHLO = src.MBWHLO
AND tgt.MBITNO = src.MBITNO
WHEN MATCHED AND src.is_deleted = true THEN DELETE
WHEN MATCHED AND COALESCE(src.is_deleted, false) = false THEN UPDATE SET *
WHEN NOT MATCHED AND COALESCE(src.is_deleted, false) = false THEN INSERT *
```

## Tables vs MI APIs

M3 exposes its data on two axes.

- **Raw tables** are the physical schema: transaction grain, every column, the shapes the [quirks guide](quirks.md) describes.
- **MI API programs** (the programs axis of this reference) are the transactional interface: business-validated reads and writes, scoped to what one call needs.

Split by workload:

- **Analytics at scale:** land the raw tables. APIs paginate, throttle and reshape, and rebuilding a fact table through them is slow and lossy.
- **Operational integration** (writes, small lookups, anything that must respect M3's business logic): call the MI APIs. Writing to landed tables is never an option, and re-implementing M3's validation in SQL is a trap.

The reference documents both so you can see where a screen's data lives and which API reaches the same records. Each program page lists its backing tables with SQL that reads them directly.

## Maintenance work orders

MOS100 manages maintenance work orders. Infor documents three table roles for this process:

- `MMOHED`: maintenance order headers.
- `MMOOPE`: maintenance order operations.
- `MMOMAT`: maintenance order materials.

This reference gives orientation only for maintenance work orders. These tables are not yet in the field catalog, and no executable joins are included. Verify column prefixes, fields, complete keys and status values against authorized metadata before building an extract.

Sources: Infor's [equipment/work-order process](https://docs.infor.com/m3udi/latest/en-us/m3beud/slsmgmths/vjt1567546031722.html) and [maintenance archiving inventory](https://docs.infor.com/m3udi/latest/en-us/m3beud/appfoundhs/hys1567534181194.html).
