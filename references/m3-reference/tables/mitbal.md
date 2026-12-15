# MITBAL - The item/warehouse record

**Prefix:** MB · **Data class:** balance · **Module:** Inventory & Warehouse · **Scope:** Company-partitioned (CONO) · **Parent:** MITMAS

Source: https://summit-bi.com/resources/m3-reference/tables/mitbal · Verified: September 2026

The item/warehouse record - one row per item and warehouse, pairing planning policy (safety stock, reorder point, lead time, main supplier) with the warehouse-level on-hand and allocated balances

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **balance (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Parent & satellites

MITBAL is a satellite of MITMAS — many rows here per MITMAS row; join on ITNO plus the CONO (exact ON clause under Join details below).

MITBAL is the parent master for MITLOC — each carries many rows per MITBAL row at its own grain.

## Fields

10 fields · 3 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MBCONO | CONO | K | Company |
| MBWHLO | WHLO | K | Warehouse |
| MBITNO | ITNO | K | Item number |
| MBSTAT | STAT | | Item/warehouse status - whether the item is active in this warehouse (flag: Status) |
| MBSTQT | STQT | | On-hand balance in the warehouse, in the basic unit |
| MBALQT | ALQT | | Allocated quantity - stock reserved against demand but not yet issued |
| MBSSQT | SSQT | | Safety stock quantity for the item in this warehouse |
| MBREOP | REOP | | Reorder point that triggers replenishment for the item in this warehouse |
| MBLEAT | LEAT | | Lead time in days used by planning for this item/warehouse |
| MBSUNO | SUNO | | Main supplier for replenishing the item in this warehouse - the default sourcing join to CIDMAS |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITBAL on Databricks: the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITBAL — The item/warehouse record - one row per item and warehouse, pairing planning policy (safety stock, reorder point, lead time, main supplier) with the warehouse-level on-hand and allocated balances
-- Purpose: Column-selected read of MITBAL — auto-generated from field metadata
-- Grain  : One row per company (CONO) + MBWHLO + MBITNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  ib.MBCONO AS "Company",
  ib.MBWHLO AS "Warehouse",
  ib.MBITNO AS "Item number",
  ib.MBSTAT AS "Item/warehouse status - whether the item is active in this warehouse",  -- status: decode ib.MBSTAT against your configuration — see quirks guide #statuses
  ib.MBSTQT AS "On-hand balance in the warehouse, in the basic unit",
  ib.MBALQT AS "Allocated quantity - stock reserved against demand but not yet issued",
  ib.MBSSQT AS "Safety stock quantity for the item in this warehouse",
  ib.MBREOP AS "Reorder point that triggers replenishment for the item in this warehouse",
  ib.MBLEAT AS "Lead time in days used by planning for this item/warehouse",
  ib.MBSUNO AS "Main supplier for replenishing the item in this warehouse - the default sourcing join to CIDMAS"
FROM <catalog>.<schema>.MITBAL ib
WHERE
  ib.MBCONO = <company>
  -- AND ib.MBWHLO = '<WHLO>'
  -- AND ib.MBITNO = '<ITNO>'
ORDER BY ib.MBWHLO;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITBAL → MITMAS** (foreign key · N:1): `ON MITBAL.MBITNO = MITMAS.MMITNO AND MITBAL.MBCONO = MITMAS.MMCONO`
- **MITBAL → MITWHL** (foreign key · N:1): `ON MITBAL.MBWHLO = MITWHL.MWWHLO AND MITBAL.MBCONO = MITWHL.MWCONO`
- **MITBAL → CIDMAS** (foreign key · N:1): `ON MITBAL.MBSUNO = CIDMAS.IDSUNO AND MITBAL.MBCONO = CIDMAS.IDCONO`
- **MITLOC → MITBAL** (foreign key · N:1): `ON MITLOC.MLWHLO = MITBAL.MBWHLO AND MITLOC.MLITNO = MITBAL.MBITNO AND MITLOC.MLCONO = MITBAL.MBCONO`

## Programs That Use This Table

- **MMS002** - Item/warehouse maintenance - connects items to warehouses and manages the MITBAL planning parameters. Primary source · Interactive
- **MMS080** - Material plan - the per-item, per-warehouse view over MITPLO where planners work supply and demand. Interactive
- **MMS200MI** - Item API - reads and maintains items and their warehouse connections programmatically. API

## More Inventory & Warehouse tables

- **MITLOC** - The location-level balance - one row per item, warehouse, location, lot, and receipt, holding the physical on-hand at the finest grain M3 tracks stock; warehouse-level figures in MITBAL are the roll-up of these rows
- **MITTRA** - The stock transaction ledger - one row per inventory movement (receipt, issue, transfer, adjustment) with its transaction type, quantity, date, and the order reference that caused it
- **MITWHL** - The warehouse master - one row per warehouse with its name, facility, and warehouse type; the WHLO every balance and movement carries resolves here
- **MILOMA** - The lot master - one row per item and lot (batch) number, carrying the lot's identity and life-cycle dates; location balances and allocations reference it by BANO
- **MITALO** - Allocations - one row per item, location, and lot allocated to a specific order line, connecting demand (the order reference) to the exact stock that will fill it; the bridge between order lines and MITLOC balances
