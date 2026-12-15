# ODHEAD - The invoiced-delivery header

**Prefix:** UA · **Data class:** transaction · **Module:** Deliveries · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/odhead · Verified: September 2026

The invoiced-delivery header - one row per delivered and invoiced customer order delivery, carrying the invoice number and date, payer, and currency; the payment term is part of its key, so one delivery can settle under more than one term; it carries no direction column, so its DLIX join to MHDISH matches on the delivery index alone

## Header & line

ODHEAD is the header for its lines in ODLINE .

## Fields

10 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| UACONO | CONO | K | Company |
| UAORNO | ORNO | K | Customer order number |
| UADLIX | DLIX | K | Delivery index the invoiced delivery corresponds to |
| UATEPY | TEPY | K | Payment terms - part of the key, so one delivery can settle under more than one term |
| UAIVNO | IVNO |  | Invoice number the delivery was billed on |
| UAIVDT | IVDT |  | Invoice date |
| UACUNO | CUNO |  | Customer the delivery was made to |
| UAPYNO | PYNO |  | Payer - the customer billed, when different from the receiver |
| UACUCD | CUCD |  | Invoice currency |
| UAWHLO | WHLO |  | Warehouse the delivery shipped from |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading ODHEAD on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : ODHEAD — The invoiced-delivery header - one row per delivered and invoiced customer order delivery, carrying the invoice number and date, payer, and currency; the payment term is part of its key, so one delivery can settle under more than one term; it carries no direction column, so its DLIX join to MHDISH matches on the delivery index alone
-- Purpose: Column-selected read of ODHEAD — auto-generated from field metadata
-- Grain  : One row per company (CONO) + UAORNO + UADLIX + UATEPY
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  o.UACONO AS "Company",
  o.UAORNO AS "Customer order number",
  o.UADLIX AS "Delivery index the invoiced delivery corresponds to",
  o.UATEPY AS "Payment terms - part of the key, so one delivery can settle under more than one term",
  o.UAIVNO AS "Invoice number the delivery was billed on",
  CASE WHEN o.UAIVDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(o.UAIVDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Invoice date",  -- YYYYMMDD, 0 → NULL
  o.UACUNO AS "Customer the delivery was made to",
  o.UAPYNO AS "Payer - the customer billed, when different from the receiver",
  o.UACUCD AS "Invoice currency",
  o.UAWHLO AS "Warehouse the delivery shipped from"
FROM <catalog>.<schema>.ODHEAD o
WHERE
  o.UACONO = <company>
  -- AND o.UAORNO = '<ORNO>'
  -- AND o.UAIVDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND o.UAIVDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY o.UAORNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- ODHEAD → OOHEAD foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UAORNO = OOHEAD.OAORNO AND ODHEAD.UACONO = OOHEAD.OACONO`
- ODHEAD → OCUSMA foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UACUNO = OCUSMA.OKCUNO AND ODHEAD.UACONO = OCUSMA.OKCONO`
- ODHEAD → MHDISH foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UADLIX = MHDISH.OQDLIX AND ODHEAD.UACONO = MHDISH.OQCONO`
- ODHEAD → ODLINE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UAORNO = ODLINE.UBORNO AND ODHEAD.UADLIX = ODLINE.UBDLIX AND ODHEAD.UATEPY = ODLINE.UBTEPY AND ODHEAD.UACONO = ODLINE.UBCONO`

## Programs That Use This Table

- **OIS180** - Customer order invoice print - invoices delivered orders into ODHEAD/ODLINE, and where the invoice date and the accounting date part ways in order-to-cash (Primary source; Interactive)
