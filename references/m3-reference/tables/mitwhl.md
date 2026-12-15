# MITWHL - The warehouse master

**Prefix:** MW · **Data class:** master · **Module:** Inventory & Warehouse · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mitwhl · Verified: September 2026

The warehouse master - one row per warehouse with its name, facility, and warehouse type; the WHLO every balance and movement carries resolves here

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **master (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Fields

5 fields · 2 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MWCONO | CONO | K | Company |
| MWWHLO | WHLO | K | Warehouse - the code balances and movements carry |
| MWWHNM | WHNM | | Warehouse name |
| MWFACI | FACI | | Facility the warehouse belongs to - the costing/manufacturing level between division and warehouse |
| MWWHTY | WHTY | | Warehouse type - the code classifying how the warehouse is used |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITWHL on Databricks: the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITWHL — The warehouse master - one row per warehouse with its name, facility, and warehouse type; the WHLO every balance and movement carries resolves here
-- Purpose: Column-selected read of MITWHL — auto-generated from field metadata
-- Grain  : One row per company (CONO) + MWWHLO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  w.MWCONO AS "Company",
  w.MWWHLO AS "Warehouse - the code balances and movements carry",
  w.MWWHNM AS "Warehouse name",
  w.MWFACI AS "Facility the warehouse belongs to - the costing/manufacturing level between division and warehouse",
  w.MWWHTY AS "Warehouse type - the code classifying how the warehouse is used"
FROM <catalog>.<schema>.MITWHL w
WHERE
  w.MWCONO = <company>
  -- AND w.MWWHLO = '<WHLO>'
ORDER BY w.MWWHLO;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITBAL → MITWHL** (foreign key · N:1): `ON MITBAL.MBWHLO = MITWHL.MWWHLO AND MITBAL.MBCONO = MITWHL.MWCONO`
- **MITLOC → MITWHL** (foreign key · N:1): `ON MITLOC.MLWHLO = MITWHL.MWWHLO AND MITLOC.MLCONO = MITWHL.MWCONO`
- **MITTRA → MITWHL** (foreign key · N:1): `ON MITTRA.MTWHLO = MITWHL.MWWHLO AND MITTRA.MTCONO = MITWHL.MWCONO`
- **OOLINE → MITWHL** (foreign key · N:1): `ON OOLINE.OBWHLO = MITWHL.MWWHLO AND OOLINE.OBCONO = MITWHL.MWCONO`
- **MPLINE → MITWHL** (foreign key · N:1): `ON MPLINE.IBWHLO = MITWHL.MWWHLO AND MPLINE.IBCONO = MITWHL.MWCONO`
- **MITALO → MITWHL** (foreign key · N:1): `ON MITALO.MQWHLO = MITWHL.MWWHLO AND MITALO.MQCONO = MITWHL.MWCONO`
- **MHDISH → MITWHL** (foreign key · N:1): `ON MHDISH.OQWHLO = MITWHL.MWWHLO AND MHDISH.OQCONO = MITWHL.MWCONO`
- **MWOHED → MITWHL** (foreign key · N:1): `ON MWOHED.VHWHLO = MITWHL.MWWHLO AND MWOHED.VHCONO = MITWHL.MWCONO`
- **MITPLO → MITWHL** (foreign key · N:1): `ON MITPLO.MOWHLO = MITWHL.MWWHLO AND MITPLO.MOCONO = MITWHL.MWCONO`
- **MITWHL → CFACIL** (foreign key · N:1): `ON MITWHL.MWFACI = CFACIL.CFFACI AND MITWHL.MWCONO = CFACIL.CFCONO`

## Programs That Use This Table

- **MMS002** - Item/warehouse maintenance - connects items to warehouses and manages the MITBAL planning parameters. Interactive

## More Inventory & Warehouse tables

- **MILOMA** - The lot master - one row per item and lot (batch) number, carrying the lot's identity and life-cycle dates; location balances and allocations reference it by BANO
- **MITALO** - Allocations - one row per item, location, and lot allocated to a specific order line, connecting demand (the order reference) to the exact stock that will fill it; the bridge between order lines and MITLOC balances
- **MITBAL** - The item/warehouse record - one row per item and warehouse, pairing planning policy (safety stock, reorder point, lead time, main supplier) with the warehouse-level on-hand and allocated balances
- **MITLOC** - The location-level balance - one row per item, warehouse, location, lot, and receipt, holding the physical on-hand at the finest grain M3 tracks stock; warehouse-level figures in MITBAL are the roll-up of these rows
- **MITTRA** - The stock transaction ledger - one row per inventory movement (receipt, issue, transfer, adjustment) with its transaction type, quantity, date, and the order reference that caused it
