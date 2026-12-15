# MWOHED - The manufacturing order header

**Prefix:** VH · **Data class:** transaction · **Module:** Manufacturing · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mwohed · Verified: September 2026

The manufacturing order header - one row per order, carrying the product being made, its status ladder, ordered and completed quantities, and start/finish dates; the manufactured product number joins to the item master on ITNO

## Header & line

MWOHED is the header for its lines in MWOMAT and MWOOPE .

## Fields

10 fields · 3 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| VHCONO | CONO | K | Company |
| VHFACI | FACI | K | Facility the order is manufactured in |
| VHMFNO | MFNO | K | Manufacturing order number |
| VHWHST | WHST |  | Order status - the two-char ladder the order walks from creation through release, reporting, and completion |
| VHPRNO | PRNO |  | Product being manufactured - joins to the item master on ITNO |
| VHORQT | ORQT |  | Ordered quantity to manufacture |
| VHMAQT | MAQT |  | Quantity manufactured (completed) so far |
| VHSTDT | STDT |  | Planned start date |
| VHFIDT | FIDT |  | Planned finish date |
| VHWHLO | WHLO |  | Warehouse the finished product is received into |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MWOHED on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MWOHED — The manufacturing order header - one row per order, carrying the product being made, its status ladder, ordered and completed quantities, and start/finish dates; the manufactured product number joins to the item master on ITNO
-- Purpose: Column-selected read of MWOHED — auto-generated from field metadata
-- Grain  : One row per company (CONO) + VHFACI + VHMFNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  wo.VHCONO AS "Company",
  wo.VHFACI AS "Facility the order is manufactured in",
  wo.VHMFNO AS "Manufacturing order number",
  wo.VHWHST AS "Order status - the two-char ladder the order walks from creation through release, reporting, and completion",  -- status: decode wo.VHWHST against your configuration — see quirks guide #statuses
  wo.VHPRNO AS "Product being manufactured - joins to the item master on ITNO",
  wo.VHORQT AS "Ordered quantity to manufacture",
  wo.VHMAQT AS "Quantity manufactured (completed) so far",
  CASE WHEN wo.VHSTDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(wo.VHSTDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Planned start date",  -- YYYYMMDD, 0 → NULL
  CASE WHEN wo.VHFIDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(wo.VHFIDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Planned finish date",  -- YYYYMMDD, 0 → NULL
  wo.VHWHLO AS "Warehouse the finished product is received into"
FROM <catalog>.<schema>.MWOHED wo
WHERE
  wo.VHCONO = <company>
  -- AND wo.VHFACI = '<FACI>'
  -- AND wo.VHMFNO = '<MFNO>'
  -- AND wo.VHFIDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND wo.VHFIDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY wo.VHFACI;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MWOHED → CFACIL foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHFACI = CFACIL.CFFACI AND MWOHED.VHCONO = CFACIL.CFCONO`
- MWOHED → MITWHL foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHWHLO = MITWHL.MWWHLO AND MWOHED.VHCONO = MITWHL.MWCONO`
- MWOHED → MWOMAT header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHMFNO = MWOMAT.VMMFNO AND MWOHED.VHFACI = MWOMAT.VMFACI AND MWOHED.VHCONO = MWOMAT.VMCONO`
- MWOHED → MWOOPE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHMFNO = MWOOPE.VOMFNO AND MWOHED.VHFACI = MWOOPE.VOFACI AND MWOHED.VHCONO = MWOOPE.VOCONO`

## Programs That Use This Table

- **PMS100** - Manufacturing order maintenance - where MWOHED orders are opened, rescheduled, and managed through their status ladder (Primary source; Interactive)
- **PMS100MI** - Manufacturing order API - creates, deletes, and reads manufacturing orders programmatically (Primary source; API)
