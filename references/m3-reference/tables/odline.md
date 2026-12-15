# ODLINE - The invoiced-delivery line

**Prefix:** UB · **Data class:** transaction · **Module:** Deliveries · **Scope:** Company-partitioned (CONO) · **Header:** ODHEAD

Source: https://summit-bi.com/resources/m3-reference/tables/odline · Verified: September 2026

The invoiced-delivery line - one row per invoiced order line per delivery, with the invoiced quantity and price; the revenue-at-line grain of order-to-cash analytics, joined to its header by ORNO + DLIX + payment term

## Header & line

ODLINE lines join back to their header ODHEAD — and the CONO — so a line never fans out across companies.

## Fields

9 fields · 6 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| UBCONO | CONO | K | Company |
| UBORNO | ORNO | K | Customer order number |
| UBPONR | PONR | K | Order line number |
| UBPOSX | POSX | K | Line suffix |
| UBDLIX | DLIX | K | Delivery index the line was invoiced under |
| UBTEPY | TEPY | K | Payment terms - part of the key, mirroring the header |
| UBITNO | ITNO |  | Item invoiced |
| UBIVQT | IVQT |  | Invoiced quantity on this delivery line |
| UBSAPR | SAPR |  | Sales price the line was invoiced at |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading ODLINE on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : ODLINE — The invoiced-delivery line - one row per invoiced order line per delivery, with the invoiced quantity and price; the revenue-at-line grain of order-to-cash analytics, joined to its header by ORNO + DLIX + payment term
-- Purpose: Column-selected read of ODLINE — auto-generated from field metadata
-- Grain  : One row per company (CONO) + UBORNO + UBPONR + UBPOSX + UBDLIX + UBTEPY
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  o.UBCONO AS "Company",
  o.UBORNO AS "Customer order number",
  o.UBPONR AS "Order line number",
  o.UBPOSX AS "Line suffix",
  o.UBDLIX AS "Delivery index the line was invoiced under",
  o.UBTEPY AS "Payment terms - part of the key, mirroring the header",
  o.UBITNO AS "Item invoiced",
  o.UBIVQT AS "Invoiced quantity on this delivery line",
  o.UBSAPR AS "Sales price the line was invoiced at"
FROM <catalog>.<schema>.ODLINE o
WHERE
  o.UBCONO = <company>
  -- AND o.UBORNO = '<ORNO>'
ORDER BY o.UBORNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- ODHEAD → ODLINE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UAORNO = ODLINE.UBORNO AND ODHEAD.UADLIX = ODLINE.UBDLIX AND ODHEAD.UATEPY = ODLINE.UBTEPY AND ODHEAD.UACONO = ODLINE.UBCONO`
- ODLINE → MITMAS foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODLINE.UBITNO = MITMAS.MMITNO AND ODLINE.UBCONO = MITMAS.MMCONO`

## Programs That Use This Table

- **OIS180** - Customer order invoice print - invoices delivered orders into ODHEAD/ODLINE, and where the invoice date and the accounting date part ways in order-to-cash (Interactive)
