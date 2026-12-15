# OCUSMA - The customer master

**Prefix:** OK · **Data class:** master · **Module:** Customer Orders · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/ocusma · Verified: September 2026

The customer master - one row per customer per company, with name and address, country, currency, and the default payment, delivery, and sales-rep terms new orders inherit

## Fields

15 fields · 2 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| OKCONO | CONO | K | Company |
| OKCUNO | CUNO | K | Customer number - the natural key order headers join on |
| OKSTAT | STAT |  | Customer status - whether the customer is active for new business |
| OKCUNM | CUNM |  | Customer name |
| OKCUA1 | CUA1 |  | Customer address, first line |
| OKTOWN | TOWN |  | City |
| OKCSCD | CSCD |  | Country code |
| OKCUCD | CUCD |  | Currency the customer trades in |
| OKTEPY | TEPY |  | Payment terms new orders and invoices inherit |
| OKTEDL | TEDL |  | Delivery terms new orders inherit |
| OKMODL | MODL |  | Delivery method new orders inherit |
| OKSMCD | SMCD |  | Salesperson responsible for the customer |
| OKECAR | ECAR |  | Area, state, or province within the customer's country - the geographic slice for regional sales analytics |
| OKPONO | PONO |  | Postal code |
| OKPHNO | PHNO |  | Telephone number |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading OCUSMA on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : OCUSMA — The customer master - one row per customer per company, with name and address, country, currency, and the default payment, delivery, and sales-rep terms new orders inherit
-- Purpose: Column-selected read of OCUSMA — auto-generated from field metadata
-- Grain  : One row per company (CONO) + OKCUNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  c.OKCONO AS "Company",
  c.OKCUNO AS "Customer number - the natural key order headers join on",
  c.OKSTAT AS "Customer status - whether the customer is active for new business",  -- status: decode c.OKSTAT against your configuration — see quirks guide #statuses
  c.OKCUNM AS "Customer name",
  c.OKCUA1 AS "Customer address, first line",
  c.OKTOWN AS "City",
  c.OKCSCD AS "Country code",
  c.OKCUCD AS "Currency the customer trades in",
  c.OKTEPY AS "Payment terms new orders and invoices inherit",
  c.OKTEDL AS "Delivery terms new orders inherit",
  c.OKMODL AS "Delivery method new orders inherit",
  c.OKSMCD AS "Salesperson responsible for the customer",
  c.OKECAR AS "Area, state, or province within the customer's country - the geographic slice for regional sales analytics",
  c.OKPONO AS "Postal code",
  c.OKPHNO AS "Telephone number"
FROM <catalog>.<schema>.OCUSMA c
WHERE
  c.OKCONO = <company>
  -- AND c.OKCUNO = '<CUNO>'
ORDER BY c.OKCUNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- OOHEAD → OCUSMA foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON OOHEAD.OACUNO = OCUSMA.OKCUNO AND OOHEAD.OACONO = OCUSMA.OKCONO`
- ODHEAD → OCUSMA foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UACUNO = OCUSMA.OKCUNO AND ODHEAD.UACONO = OCUSMA.OKCONO`
- FSLEDG → OCUSMA foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FSLEDG.ESCUNO = OCUSMA.OKCUNO AND FSLEDG.ESCONO = OCUSMA.OKCONO`

## Programs That Use This Table

- **CRS610** - Customer maintenance - where customers are created and their OCUSMA terms managed (Primary source; Interactive)
- **CRS610MI** - Customer API - reads and maintains customers programmatically (Primary source; API)
- **OIS100** - Customer order entry - creates and maintains customer orders, writing the OOHEAD/OOLINE pair (Interactive)
