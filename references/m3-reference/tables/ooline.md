# OOLINE - The customer order line

**Prefix:** OB · **Data class:** transaction · **Module:** Customer Orders · **Scope:** Company-partitioned (CONO) · **Header:** OOHEAD

Source: https://summit-bi.com/resources/m3-reference/tables/ooline · Verified: September 2026

The customer order line - one row per ordered item with quantities across the ordered/delivered/invoiced flow, price, warehouse, and planned delivery date; the core sell-side transaction, joined to its header by ORNO

## Header & line

OOLINE lines join back to their header OOHEAD — and the CONO — so a line never fans out across companies.

## Fields

14 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| OBCONO | CONO | K | Company |
| OBORNO | ORNO | K | Customer order number |
| OBPONR | PONR | K | Order line number |
| OBPOSX | POSX | K | Line suffix - subdivides a line when it is split (e.g. partial deliveries) |
| OBORST | ORST |  | Line status - two independent numerals, lowest and furthest degree of processing, so mixed pairs like 46 mean partly picked, partly delivered |
| OBITNO | ITNO |  | Item ordered |
| OBORQT | ORQT |  | Ordered quantity in the basic unit |
| OBDLQT | DLQT |  | Delivered quantity so far |
| OBIVQT | IVQT |  | Invoiced quantity so far |
| OBSAPR | SAPR |  | Sales price per price unit on the line |
| OBWHLO | WHLO |  | Warehouse the line ships from |
| OBDWDT | DWDT |  | Planned delivery date for the line |
| OBORQA | ORQA |  | Ordered quantity in the alternate (order) unit of measure - the basic-unit figure sits in ORQT alongside it |
| OBSAAM | SAAM |  | Line sales amount - divided by the ordered quantity it yields the unit base price |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading OOLINE on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL, verified status ladders are decoded and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : OOLINE — The customer order line - one row per ordered item with quantities across the ordered/delivered/invoiced flow, price, warehouse, and planned delivery date; the core sell-side transaction, joined to its header by ORNO
-- Purpose: Column-selected read of OOLINE — auto-generated from field metadata
-- Grain  : One row per company (CONO) + OBORNO + OBPONR + OBPOSX
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). All curated status values are decoded inline. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  ol.OBCONO AS "Company",
  ol.OBORNO AS "Customer order number",
  ol.OBPONR AS "Order line number",
  ol.OBPOSX AS "Line suffix - subdivides a line when it is split (e.g. partial deliveries)",
  CASE ol.OBORST WHEN '05' THEN 'Quotation' WHEN '10' THEN 'Preliminary' WHEN '22' THEN 'Left to allocate' WHEN '23' THEN 'Partially allocated' WHEN '24' THEN 'Partly to allocate, partly on printed picking list' WHEN '26' THEN 'Partly to allocate, partly delivered' WHEN '27' THEN 'Partly to allocate, partly invoiced' WHEN '33' THEN 'Allocated' WHEN '34' THEN 'Allocated, partly on printed picking list' WHEN '36' THEN 'Allocated, partly delivered' WHEN '37' THEN 'Allocated, partly invoiced' WHEN '44' THEN 'Picking list printed' WHEN '46' THEN 'Picking list printed, partly delivered' WHEN '47' THEN 'Picking list printed, partly invoiced' WHEN '66' THEN 'Delivered' WHEN '67' THEN 'Delivered, partly invoiced' WHEN '77' THEN 'Invoiced' WHEN '99' THEN 'Completed without delivery' ELSE ol.OBORST END AS "Line status - two independent numerals, lowest and furthest degree of processing, so mixed pairs like 46 mean partly picked, partly delivered",  -- status: ORST_LINE (all 18 curated values)
  ol.OBITNO AS "Item ordered",
  ol.OBORQT AS "Ordered quantity in the basic unit",
  ol.OBDLQT AS "Delivered quantity so far",
  ol.OBIVQT AS "Invoiced quantity so far",
  ol.OBSAPR AS "Sales price per price unit on the line",
  ol.OBWHLO AS "Warehouse the line ships from",
  CASE WHEN ol.OBDWDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(ol.OBDWDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Planned delivery date for the line",  -- YYYYMMDD, 0 → NULL
  ol.OBORQA AS "Ordered quantity in the alternate (order) unit of measure - the basic-unit figure sits in ORQT alongside it",
  ol.OBSAAM AS "Line sales amount - divided by the ordered quantity it yields the unit base price"
FROM <catalog>.<schema>.OOLINE ol
WHERE
  ol.OBCONO = <company>
  -- AND ol.OBORNO = '<ORNO>'
  -- AND ol.OBDWDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND ol.OBDWDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY ol.OBORNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- OOHEAD → OOLINE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON OOHEAD.OAORNO = OOLINE.OBORNO AND OOHEAD.OACONO = OOLINE.OBCONO`
- OOLINE → MITMAS foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON OOLINE.OBITNO = MITMAS.MMITNO AND OOLINE.OBCONO = MITMAS.MMCONO`
- OOLINE → MITWHL foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON OOLINE.OBWHLO = MITWHL.MWWHLO AND OOLINE.OBCONO = MITWHL.MWCONO`

## Programs That Use This Table

- **OIS100** - Customer order entry - creates and maintains customer orders, writing the OOHEAD/OOLINE pair (Interactive)
- **OIS100MI** - Customer order API - creates, reads, and maintains customer orders programmatically (API)
- **OIS101** - Customer order line entry - the line-level screen reached from OIS100, where the OOLINE rows under an OOHEAD header are entered and changed (Primary source; Interactive)
- **OIS300** - Customer order overview - the order-book view planners and customer service work from (Interactive)
