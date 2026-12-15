# MITALO - Allocations

**Prefix: MQ · Data class: transaction · Module: Inventory & Warehouse · Scope: Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/mitalo · Verified: September 2026

Allocations - one row per item, location, and lot allocated to a specific order line, connecting demand (the order reference) to the exact stock that will fill it; the bridge between order lines and MITLOC balances

## Fields

9 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | MQCONO | CONO | Company | numeric |  |  |
| Key | MQWHLO | WHLO | Warehouse | alphanumeric |  |  |
| Key | MQITNO | ITNO | Item number | alphanumeric |  |  |
| Key | MQWHSL | WHSL | Stock location the allocation points at | alphanumeric |  |  |
| Key | MQBANO | BANO | Lot (batch) number allocated | alphanumeric |  |  |
|  | MQORCA | ORCA | Order category of the demand being served (customer order, manufacturing order…) | alphanumeric |  |  |
|  | MQRIDN | RIDN | Order number of the demand line the stock is allocated to | alphanumeric |  |  |
|  | MQRIDL | RIDL | Order line number of the demand | numeric |  |  |
|  | MQALQT | ALQT | Allocated quantity | numeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITALO on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MITALO — Allocations - one row per item, location, and lot allocated to a specific order line, connecting demand (the order reference) to the exact stock that will fill it; the bridge between order lines and MITLOC balances
-- Purpose: Column-selected read of MITALO — auto-generated from field metadata
-- Grain  : Transaction-grain — finer than company (CONO) + MQWHLO + MQITNO + MQWHSL + MQBANO; the full row key is not yet cataloged (see the table description)
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.MQCONO AS "Company",
  m.MQWHLO AS "Warehouse",
  m.MQITNO AS "Item number",
  m.MQWHSL AS "Stock location the allocation points at",
  m.MQBANO AS "Lot (batch) number allocated",
  m.MQORCA AS "Order category of the demand being served (customer order, manufacturing order…)",
  m.MQRIDN AS "Order number of the demand line the stock is allocated to",
  m.MQRIDL AS "Order line number of the demand",
  m.MQALQT AS "Allocated quantity"
FROM <catalog>.<schema>.MITALO m
WHERE
  m.MQCONO = <company>
  -- AND m.MQWHLO = '<WHLO>'
  -- AND m.MQITNO = '<ITNO>'
  -- AND m.MQWHSL = '<WHSL>'
  -- AND m.MQBANO = '<BANO>'
ORDER BY m.MQWHLO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MITALO→[MITMAS](/resources/m3-reference/tables/mitmas) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITALO.MQITNO = MITMAS.MMITNO AND MITALO.MQCONO = MITMAS.MMCONO`
- MITALO→[MITWHL](/resources/m3-reference/tables/mitwhl) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITALO.MQWHLO = MITWHL.MWWHLO AND MITALO.MQCONO = MITWHL.MWCONO`
- MITALO→[MILOMA](/resources/m3-reference/tables/miloma) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITALO.MQBANO = MILOMA.LMBANO AND MITALO.MQITNO = MILOMA.LMITNO AND MITALO.MQCONO = MILOMA.LMCONO`

## Programs That Use This Table

- [MWS410 — Delivery toolbox - the delivery workbench where MHDISH deliveries are monitored and driven through picking and dispatch](/resources/m3-reference/programs/mws410)
  Interactive
