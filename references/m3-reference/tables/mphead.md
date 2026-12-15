# MPHEAD - The purchase order header

**Prefix:** IA · **Data class:** transaction · **Module:** Purchasing · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mphead · Verified: September 2026

The purchase order header - one row per order, carrying the supplier, order date, currency, receiving warehouse, and the lowest/highest line status pair mirroring the customer-order pattern

## Header & line

MPHEAD is the header for its lines in MPLINE .

## Fields

8 fields · 2 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| IACONO | CONO | K | Company |
| IAPUNO | PUNO | K | Purchase order number - the key order lines join on |
| IAPUSL | PUSL |  | Lowest line status on the order |
| IAPUST | PUST |  | Highest line status on the order |
| IASUNO | SUNO |  | Supplier the order is placed with |
| IAPUDT | PUDT |  | Purchase order date |
| IACUCD | CUCD |  | Order currency |
| IAWHLO | WHLO |  | Receiving warehouse for the order |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MPHEAD on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MPHEAD — The purchase order header - one row per order, carrying the supplier, order date, currency, receiving warehouse, and the lowest/highest line status pair mirroring the customer-order pattern
-- Purpose: Column-selected read of MPHEAD — auto-generated from field metadata
-- Grain  : One row per company (CONO) + IAPUNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  ph.IACONO AS "Company",
  ph.IAPUNO AS "Purchase order number - the key order lines join on",
  ph.IAPUSL AS "Lowest line status on the order",  -- status: decode ph.IAPUSL against your configuration — see quirks guide #statuses
  ph.IAPUST AS "Highest line status on the order",  -- status: decode ph.IAPUST against your configuration — see quirks guide #statuses
  ph.IASUNO AS "Supplier the order is placed with",
  CASE WHEN ph.IAPUDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(ph.IAPUDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Purchase order date",  -- YYYYMMDD, 0 → NULL
  ph.IACUCD AS "Order currency",
  ph.IAWHLO AS "Receiving warehouse for the order"
FROM <catalog>.<schema>.MPHEAD ph
WHERE
  ph.IACONO = <company>
  -- AND ph.IAPUNO = '<PUNO>'
  -- AND ph.IAPUDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND ph.IAPUDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY ph.IAPUNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MPHEAD → MPLINE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MPHEAD.IAPUNO = MPLINE.IBPUNO AND MPHEAD.IACONO = MPLINE.IBCONO`
- MPHEAD → CIDMAS foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MPHEAD.IASUNO = CIDMAS.IDSUNO AND MPHEAD.IACONO = CIDMAS.IDCONO`

## Programs That Use This Table

- **PPS200** - Purchase order maintenance - creates and maintains purchase orders, writing the MPHEAD/MPLINE pair (Primary source; Interactive)
- **PPS200MI** - Purchase order API - creates, reads, and maintains purchase orders programmatically (Primary source; API)
- **PPS220** - Purchase order line display - line-level review and mass change across the MPLINE lines of the MPHEAD orders (Interactive)
- **PPS300** - Purchase order goods receipt - reports receipts against MPLINE lines, driving the line status to 50 - or straight to 75 when direct put-away is configured - and writing the MITTRA stock transactions (Interactive)
