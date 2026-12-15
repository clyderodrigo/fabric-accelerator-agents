# MHDISH - The delivery header

**Prefix: OQ · Data class: transaction · Module: Deliveries · Scope: Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/mhdish · Verified: September 2026

The delivery header - one row per delivery (inbound or outbound, discriminated by INOU) identified by the delivery index DLIX, carrying the warehouse and the shipment it rides on; the unit picking and dispatch work against. DLIX is scoped by direction - inbound and outbound deliveries share the number space, so the key is CONO + INOU + DLIX, and a join from an order table that carries no direction column matches on DLIX alone

## Header & line

MHDISH is the header for its lines in [MHDISL](/resources/m3-reference/tables/mhdisl).

## Fields

7 fields · 3 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | OQCONO | CONO | Company | numeric |  |  |
| Key | OQINOU | INOU | Direction - inbound or outbound delivery | numeric |  |  |
| Key | OQDLIX | DLIX | Delivery index - the delivery's identity, carried by every line and document that rides on it | numeric |  |  |
|  | OQWHLO | WHLO | Warehouse the delivery ships from or arrives at | alphanumeric |  |  |
|  | OQCONN | CONN | Shipment the delivery is grouped onto | numeric |  |  |
|  | OQPGRS | PGRS | Progress status - release, picking and reporting progress; the ladder is direction-scoped by INOU, so it is not decoded here - see the quirks guide | alphanumeric |  | [Status](/resources/m3-reference/quirks#statuses "Two-char status ladder (generally '00'…'99') with unverified rungs — decode against your configuration (see the quirks guide)") |
|  | OQPIST | PIST | Packing status - whether packing is unused, not started, started, or completed for the delivery | alphanumeric |  | [Status](/resources/m3-reference/quirks#statuses "Status PIST_DISH: 00=Packing not used, 10=Packing not started, 20=Packing started but not completed, 30=Packing completed (see the quirks guide)") |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MHDISH on Databricks: verified status ladders are decoded and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MHDISH — The delivery header - one row per delivery (inbound or outbound, discriminated by INOU) identified by the delivery index DLIX, carrying the warehouse and the shipment it rides on; the unit picking and dispatch work against. DLIX is scoped by direction - inbound and outbound deliveries share the number space, so the key is CONO + INOU + DLIX, and a join from an order table that carries no direction column matches on DLIX alone
-- Purpose: Column-selected read of MHDISH — auto-generated from field metadata
-- Grain  : One row per company (CONO) + OQINOU + OQDLIX
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. All curated status values are decoded inline. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.OQCONO AS "Company",
  m.OQINOU AS "Direction - inbound or outbound delivery",
  m.OQDLIX AS "Delivery index - the delivery's identity, carried by every line and document that rides on it",
  m.OQWHLO AS "Warehouse the delivery ships from or arrives at",
  m.OQCONN AS "Shipment the delivery is grouped onto",
  m.OQPGRS AS "Progress status - release, picking and reporting progress; the ladder is direction-scoped by INOU, so it is not decoded here - see the quirks guide",  -- status: decode m.OQPGRS against your configuration — see quirks guide #statuses
  CASE m.OQPIST WHEN '00' THEN 'Packing not used' WHEN '10' THEN 'Packing not started' WHEN '20' THEN 'Packing started but not completed' WHEN '30' THEN 'Packing completed' ELSE m.OQPIST END AS "Packing status - whether packing is unused, not started, started, or completed for the delivery"  -- status: PIST_DISH (all 4 curated values)
FROM <catalog>.<schema>.MHDISH m
WHERE
  m.OQCONO = <company>
ORDER BY m.OQINOU;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MHDISH→[MITWHL](/resources/m3-reference/tables/mitwhl) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MHDISH.OQWHLO = MITWHL.MWWHLO AND MHDISH.OQCONO = MITWHL.MWCONO`
- MHDISH→[MHDISL](/resources/m3-reference/tables/mhdisl)header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MHDISH.OQDLIX = MHDISL.URDLIX AND MHDISH.OQINOU = MHDISL.URINOU AND MHDISH.OQCONO = MHDISL.URCONO`
- [ODHEAD](/resources/m3-reference/tables/odhead)→MHDISH · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON ODHEAD.UADLIX = MHDISH.OQDLIX AND ODHEAD.UACONO = MHDISH.OQCONO`

## Programs That Use This Table

- [MWS410 — Delivery toolbox - the delivery workbench where MHDISH deliveries are monitored and driven through picking and dispatch](/resources/m3-reference/programs/mws410)
  Primary source · Interactive
- [MWS420 — Picking list report - confirms picking on the MHDISH/MHDISL deliveries and updates the on-hand behind them](/resources/m3-reference/programs/mws420)
  Primary source · Interactive
