# MHDISL - The delivery line

**Prefix: UR · Data class: transaction · Module: Deliveries · Scope: Company-partitioned (CONO) · Header: MHDISH**

Source: https://summit-bi.com/resources/m3-reference/tables/mhdisl · Verified: September 2026

The delivery line - one row per order line placed on a delivery, keyed by the delivery index and the order reference; the quantity actually moving on this delivery, joined to its header by DLIX

## Header & line

MHDISL lines join back to their header [MHDISH](/resources/m3-reference/tables/mhdish) — and the CONO — so a line never fans out across companies.

## Fields

6 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | URCONO | CONO | Company | numeric |  |  |
| Key | URINOU | INOU | Direction - inbound or outbound | numeric |  |  |
| Key | URDLIX | DLIX | Delivery index of the header this line rides on | numeric |  |  |
| Key | URRIDN | RIDN | Order number of the line being delivered | alphanumeric |  |  |
| Key | URRIDL | RIDL | Order line number being delivered | numeric |  |  |
|  | URTRQT | TRQT | Quantity moving on this delivery line | numeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MHDISL on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MHDISL — The delivery line - one row per order line placed on a delivery, keyed by the delivery index and the order reference; the quantity actually moving on this delivery, joined to its header by DLIX
-- Purpose: Column-selected read of MHDISL — auto-generated from field metadata
-- Grain  : One row per company (CONO) + URINOU + URDLIX + URRIDN + URRIDL
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.URCONO AS "Company",
  m.URINOU AS "Direction - inbound or outbound",
  m.URDLIX AS "Delivery index of the header this line rides on",
  m.URRIDN AS "Order number of the line being delivered",
  m.URRIDL AS "Order line number being delivered",
  m.URTRQT AS "Quantity moving on this delivery line"
FROM <catalog>.<schema>.MHDISL m
WHERE
  m.URCONO = <company>
ORDER BY m.URINOU;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- [MHDISH](/resources/m3-reference/tables/mhdish)→MHDISLheader line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MHDISH.OQDLIX = MHDISL.URDLIX AND MHDISH.OQINOU = MHDISL.URINOU AND MHDISH.OQCONO = MHDISL.URCONO`

## Programs That Use This Table

- [MWS410 — Delivery toolbox - the delivery workbench where MHDISH deliveries are monitored and driven through picking and dispatch](/resources/m3-reference/programs/mws410)
  Interactive
- [MWS420 — Picking list report - confirms picking on the MHDISH/MHDISL deliveries and updates the on-hand behind them](/resources/m3-reference/programs/mws420)
  Interactive
