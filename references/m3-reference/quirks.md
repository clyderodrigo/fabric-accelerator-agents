# The Infor M3 Quirks Guide

Source: https://summit-bi.com/resources/m3-reference/quirks · Verified September 2026

Infor M3 models data in ways that make a first extract wrong in exactly the ways that look right: every column renamed by a table prefix, every table split by company, dates stored as numbers, statuses as two-character strings, and hundreds of code tables folded into one. The source states that the quirks and SQL are current to the verification date, and that they should be checked against current Infor and Databricks documentation before you build.

## Contents

1. [Column prefixes & aliases](#1-column-prefixes--aliases)
2. [CONO (company partitioning)](#2-cono-company-partitioning)
3. [DIVI / FACI / WHLO hierarchy](#3-divi--faci--whlo-hierarchy)
4. [Numeric YYYYMMDD dates](#4-numeric-yyyymmdd-dates)
5. [Two-char status ladders](#5-two-char-status-ladders)
6. [CSYTAB (generic code tables)](#6-csytab-generic-code-tables)
7. [Custom extension tables (CUGEX)](#7-custom-extension-tables-cugex)
8. [Audit columns](#8-audit-columns)
9. [Units of measure & quantities](#9-units-of-measure--quantities)
10. [Item keys: ITNO, BANO, REPN](#10-item-keys-itno-bano-repn)
11. [Data Lake variations](#11-data-lake-variations)

---

## 1. Column prefixes & aliases

Every physical column in M3 is the table's 2-character prefix plus a 4-character field alias. The alias is the concept, and it travels: `MMITNO` on `MITMAS`, `MBITNO` on `MITBAL`, and `OBITNO` on `OOLINE` are all `ITNO`, the item number.

The prefix rule gives you the join rule: match aliases across tables. A column whose last four characters equal another table's alias is almost always the same concept. Join on that pair, plus `CONO`, as in section 2.

```sql
-- Every physical column = the table's 2-char prefix + a 4-char field alias.
-- The alias is the concept: MMITNO on MITMAS, MBITNO on MITBAL, and OBITNO on
-- OOLINE are all ITNO — the item number. Join by matching aliases across tables.
SELECT mm.MMITNO, mm.MMITDS, mb.MBWHLO, mb.MBSTQT
FROM MITBAL mb
JOIN MITMAS mm
  ON  mm.MMITNO = mb.MBITNO      -- same alias (ITNO), different prefixes
  AND mm.MMCONO = mb.MBCONO
WHERE mb.MBCONO = 100
-- This reference shows both the physical name and the alias on every field.
```

## 2. CONO (company partitioning)

`CONO`, the numeric company key, sits on essentially every M3 table, under each table's own prefix (`MMCONO`, `OBCONO`, `CTCONO`). Natural keys are only unique within a company, so every query starts by pinning the company: `WHERE {px}CONO = <your company>`.

The trap is the join. Join two tables on the business key alone and any key that repeats across companies matches every company's copy. The join fans out silently, row counts inflate, and nothing errors. Join on `CONO` too, always.

```sql
-- CONO is the numeric company key on essentially every table. Two rules:
--   1. Always filter to your company: WHERE {px}CONO = <your company>.
--   2. When you join two tables, join on CONO TOO — or a business key that
--      repeats across companies fans the join out into a cross-company mess.
SELECT ol.OBORNO, ol.OBITNO, ol.OBORQT
FROM OOLINE ol
JOIN OOHEAD oh
  ON  oh.OAORNO = ol.OBORNO
  AND oh.OACONO = ol.OBCONO      -- the join newcomers forget
WHERE ol.OBCONO = 100
```

## 3. DIVI / FACI / WHLO hierarchy

M3's structure runs company (`CONO`) → division (`DIVI`) → facility (`FACI`) → warehouse (`WHLO`). Master data and configuration can attach at different levels of that ladder, and transactional records usually carry several of the keys at once.

For inventory questions the practical consequence is grain. `MITBAL` is the item/warehouse record (planning policy plus warehouse-level on-hand). `MITLOC` is item/location/lot, the finest grain M3 tracks stock at. Pick the grain that matches the question. A location-level answer cannot be summed from `MITBAL`, and a warehouse-level answer from `MITLOC` must be aggregated deliberately.

```sql
-- The structure hierarchy: company (CONO) → division (DIVI) → facility (FACI)
-- → warehouse (WHLO). Balances live at different grains — pick the right one:
--   MITBAL = item / warehouse         (planning policy + warehouse on-hand)
--   MITLOC = item / location / lot    (physical stock at the finest grain)
SELECT mb.MBWHLO, SUM(mb.MBSTQT) AS on_hand
FROM MITBAL mb
WHERE mb.MBCONO = 100
GROUP BY mb.MBWHLO
-- For location- or lot-level questions, aggregate MITLOC instead — MITBAL's
-- warehouse figures are the roll-up of those rows.
```

## 4. Numeric YYYYMMDD dates

M3 dates are numeric `YYYYMMDD` values, and `0` means "no date". A raw `MIN` over a delivery-date column returns 0, an `AVG` is meaningless, and a numeric `BETWEEN` quietly picks up every unset row. NULL-wrap the 0 sentinel and convert with `TO_DATE`.

Timezone caution: the entry and change dates (`RGDT`, `LMDT`, see section 8) use server time. Cloud Edition server time is UTC. On-premises server time follows the deployment's configured system time. Establish the source timezone before converting business-day boundaries.

```sql
-- M3 stores dates as numeric YYYYMMDD, and 0 means "no date". A raw MIN or AVG
-- over such a column lies. NULL-wrap the 0 sentinel and convert (this is the
-- exact expression the generated SQL uses):
SELECT
  mt.MTITNO,
  CASE WHEN mt.MTTRDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(mt.MTTRDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS transaction_date
FROM MITTRA mt
WHERE mt.MTCONO = 100
-- In Cloud Edition, server time is UTC. On-premises server time follows the
-- deployment's system-time configuration; confirm it before conversion.
```

## 5. Two-char status ladders

M3 statuses are two-character numeric strings on ladders that generally run `'00'` to `'99'`.

**Order headers carry both ends of their lines' ladder.** `OOHEAD` holds `OAORSL` (lowest line status) and `OAORST` (highest). `MPHEAD` mirrors the pattern with `IAPUSL` and `IAPUST`. An order is "fully X" only when the *lowest* status has reached X. Reading only the highest overstates progress.

**Purchase orders carry the pair at line level too.** `MPLINE` carries `IBPUSL` alongside `IBPUST`. The worked example in Infor's Purchase Order documentation is the trap: a partly received line sits at lowest `35` and highest `50`, so `WHERE IBPUST >= '50'` counts it as fully received while part of its quantity has not arrived. Test `IBPUSL` for "fully received".

**A customer order line status is two numerals.** The first is the lowest degree of processing reached across the line's quantity. The second is the furthest. The documented digits are:

| Digit | Meaning |
|---|---|
| 2 | Left to allocate |
| 3 | Allocated |
| 4 | Picking list printed |
| 6 | Delivered |
| 7 | Invoiced |
| 9 | Deleted |

`05` (quotation), `10` (preliminary) and `99` (completed without delivery) sit outside that scale. So `46` is a line partly picked and partly delivered. It is not a rung between `44` and `66`.

Trap: `WHERE OBORST >= '66'` is a string comparison against a two-digit encoding and silently drops every partially delivered line (`46`, `47`, `67`). Note also that `99` is closed but never shipped, so decoding only `66`/`77` reads it as open.

**Delivery progress status is direction-scoped.** `MHDISH` carries one progress-status field, `OQPGRS`, but two ladders, selected by the delivery direction `OQINOU`.

- Outbound deliveries: `00` not released for auto allocation, `01` released, `02` failed allocation control, `03` stopped by credit check or customer stop, `05` ready to release for picking, `50` picking list created, `90` fully reported.
- Inbound deliveries: `70` shipped from consignor, `75` partly received, `90` fully received.

The rung sets are disjoint except at `90`, where the meanings differ: outbound `90` is shipped, inbound `90` is received. `WHERE OQPGRS = '90'` over an unfiltered `MHDISH` unions shipments with receipts. Always pair `OQPGRS` with an `OQINOU` filter.

**Which ladders are decoded.** The source decodes only ladders whose values are primary-source verified. Rung meanings vary by order type and configuration. Today that is five ladders:

1. Customer-order line ladder (`OBORST` on `OOLINE`).
2. Customer-order header pair (`OAORSL`/`OAORST` on `OOHEAD`). This is a separate document with different value sets. A released order's header sits at `20`, and its lines never do.
3. Item lifecycle ladder (`MMSTAT` on `MITMAS`).
4. Purchase-order line ladder (`IBPUSL`/`IBPUST` on `MPLINE`). Partial: entry, receipt, inspection and put-away rungs are decoded. Confirmation-range and invoice-matching/closing rungs pass through as raw codes.
5. Delivery packing status (`OQPIST` on `MHDISH`): `00` packing not used through `30` packing completed.

Still raw codes on the source: the purchase-order header pair (`IAPUSL`/`IAPUST` on `MPHEAD`), the manufacturing-order status (`WHST`), the direction-scoped delivery progress status (`OQPGRS`), and the warehouse, customer and supplier statuses on `MITBAL`, `OCUSMA` and `CIDMAS`. Those three share the `STAT` alias with the item ladder but are different ladders, so the item decode must not be applied to them.

Decode unverified ladders against your own configuration, and always keep an `ELSE` passthrough. Configurations extend and skip rungs.

```sql
-- M3 statuses are two-char numeric strings on ladders generally running '00'…'99'.
-- Order headers carry BOTH ends of their lines' ladder:
--   OOHEAD: OAORSL (lowest line status) / OAORST (highest line status)
--   MPHEAD: IAPUSL (lowest)             / IAPUST (highest)
-- On purchase orders the pair reaches LINE level too:
--   MPLINE: IBPUSL (lowest)             / IBPUST (highest)
-- A partly received PO line can sit at lowest 35 / highest 50 — testing
-- IBPUST alone counts it as fully received.
SELECT
  oh.OAORNO,
  CASE oh.OAORST WHEN '00' THEN 'Entry in progress (no order lines)' WHEN '05' THEN 'Quotation' WHEN '10' THEN 'Preliminary' WHEN '20' THEN 'Final (released)' WHEN '22' THEN 'Left to allocate' WHEN '23' THEN 'Partially allocated' WHEN '24' THEN 'Partly to allocate, partly on printed picking list' WHEN '26' THEN 'Partly to allocate, partly delivered' WHEN '27' THEN 'Partly to allocate, partly invoiced' WHEN '33' THEN 'Allocated' WHEN '34' THEN 'Allocated, partly on printed picking list' WHEN '36' THEN 'Allocated, partly delivered' WHEN '37' THEN 'Allocated, partly invoiced' WHEN '44' THEN 'Picking list printed' WHEN '46' THEN 'Picking list printed, partly delivered' WHEN '47' THEN 'Picking list printed, partly invoiced' WHEN '66' THEN 'Delivered' WHEN '67' THEN 'Delivered, partly invoiced' WHEN '77' THEN 'Invoiced' WHEN '90' THEN 'Deleted (no open order lines)' WHEN '99' THEN 'Completed without delivery' ELSE oh.OAORST END AS highest_line_status,
  CASE oh.OAORSL WHEN '00' THEN 'Entry in progress (no order lines)' WHEN '05' THEN 'Quotation' WHEN '10' THEN 'Preliminary' WHEN '20' THEN 'Final (released)' WHEN '22' THEN 'Left to allocate' WHEN '23' THEN 'Partially allocated' WHEN '24' THEN 'Partly to allocate, partly on printed picking list' WHEN '26' THEN 'Partly to allocate, partly delivered' WHEN '27' THEN 'Partly to allocate, partly invoiced' WHEN '33' THEN 'Allocated' WHEN '34' THEN 'Allocated, partly on printed picking list' WHEN '36' THEN 'Allocated, partly delivered' WHEN '37' THEN 'Allocated, partly invoiced' WHEN '44' THEN 'Picking list printed' WHEN '46' THEN 'Picking list printed, partly delivered' WHEN '47' THEN 'Picking list printed, partly invoiced' WHEN '66' THEN 'Delivered' WHEN '67' THEN 'Delivered, partly invoiced' WHEN '77' THEN 'Invoiced' WHEN '90' THEN 'Deleted (no open order lines)' WHEN '99' THEN 'Completed without delivery' ELSE oh.OAORSL END AS lowest_line_status
FROM OOHEAD oh
WHERE oh.OACONO = 100;

-- A customer order LINE status is not one rung — it is TWO numerals.
-- First numeral  = lowest degree of processing reached across the line's quantity
-- Second numeral = furthest degree reached
--   2 left to allocate   3 allocated   4 picking list printed
--   6 delivered          7 invoiced    9 deleted
-- So '46' is a line partly picked and partly delivered — not a rung between 44 and 66.

-- WRONG: string comparison silently drops every partially-delivered line.
--   WHERE ol.OBORST >= '66'

-- RIGHT: test the numeral you actually mean.
SELECT
  ol.OBORNO,
  ol.OBPONR,
  CASE ol.OBORST WHEN '05' THEN 'Quotation' WHEN '10' THEN 'Preliminary' WHEN '22' THEN 'Left to allocate' WHEN '23' THEN 'Partially allocated' WHEN '24' THEN 'Partly to allocate, partly on printed picking list' WHEN '26' THEN 'Partly to allocate, partly delivered' WHEN '27' THEN 'Partly to allocate, partly invoiced' WHEN '33' THEN 'Allocated' WHEN '34' THEN 'Allocated, partly on printed picking list' WHEN '36' THEN 'Allocated, partly delivered' WHEN '37' THEN 'Allocated, partly invoiced' WHEN '44' THEN 'Picking list printed' WHEN '46' THEN 'Picking list printed, partly delivered' WHEN '47' THEN 'Picking list printed, partly invoiced' WHEN '66' THEN 'Delivered' WHEN '67' THEN 'Delivered, partly invoiced' WHEN '77' THEN 'Invoiced' WHEN '99' THEN 'Completed without delivery' ELSE ol.OBORST END AS line_status,
  LEFT(ol.OBORST, 1)  AS lowest_progress,
  RIGHT(ol.OBORST, 1) AS furthest_progress
FROM OOLINE ol
WHERE ol.OBCONO = 100
  -- fully delivered: the LOWEST numeral has reached 6
  AND LEFT(ol.OBORST, 1) >= '6'
  AND ol.OBORST NOT IN ('05', '10', '99')   -- exceptions are not on the digit scale
```

## 6. CSYTAB (generic code tables)

Hundreds of logical code tables share the one physical `CSYTAB`, discriminated by the `STCO` constant. A coded field elsewhere decodes by matching its value against `STKY` under the right `STCO`, then selecting the `CTTX40` text. This is M3's equivalent of the JD Edwards UDC.

Two traps in the join. Omit the `STCO` restriction and you match unrelated code tables that share a key value. Texts also repeat per language code (`CTLNCD`), so filter to one language or every decoded name multiplies by the number of installed languages.

```sql
-- Hundreds of logical code tables share the one physical CSYTAB, discriminated
-- by the STCO constant. Decode a coded field by matching its value against STKY
-- under the right STCO — and filter to one language, or names multiply:
SELECT mm.MMITNO, mm.MMITGR, ct.CTTX40 AS item_group_name
FROM MITMAS mm
LEFT JOIN CSYTAB ct
  ON  ct.CTCONO = mm.MMCONO
  AND ct.CTSTCO = '<code table>'   -- the STCO constant naming the logical code table
  AND ct.CTSTKY = mm.MMITGR        -- the coded field's value
  AND ct.CTLNCD = 'GB'             -- one language code
WHERE mm.MMCONO = 100
```

## 7. Custom extension tables (CUGEX)

When an implementer needs a field M3 does not ship, it usually lands in one of three generic extension tables rather than a new column on the host table:

- `CUGEX1`: mixed alpha, numeric and date fields.
- `CUGEX2`: numeric.
- `CUGEX3`: alphanumeric.

They are maintained through the `CUSEXTMI` API and configured in `CMS080`/`CMS081`. Each row names its host table in a `FILE` column and identifies the host record through up to eight generic key columns, `PK01` to `PK08`. Which host key each `PK` column holds is a per-site configuration choice. Field prefixes are `F1`/`F2`/`F3` (for example `F1A030` to `F1A930` for alpha, `F1N096` to `F1N996` for numeric).

Analytics warning: you cannot write the join without knowing your site's configuration. The same `PK01` may be a customer number on one deployment and an item number on the next. The physical key layout is only partly documented publicly. Treat the snippet as the shape, not the answer, and confirm which columns exist in your landed schema.

```sql
-- M3 lets implementers bolt customer-specific fields onto any table via the
-- generic extension tables CUGEX1 (mixed alpha/numeric/date), CUGEX2 (numeric),
-- CUGEX3 (alphanumeric) — maintained through the CUSEXTMI API, configured in
-- CMS080/CMS081. Column prefixes are F1/F2/F3 (F1A030…A930 alpha, F1N096…N996
-- numeric). FILE names the host table; generic keys PK01…PK08 are mapped to the
-- host table's real key PER SITE — verify your CMS080 config before joining.
-- Example shape: a site that extended the customer master with PK01 = customer:
SELECT c.OKCUNO, c.OKCUNM, x.F1A030 AS custom_attribute
FROM OCUSMA c
LEFT JOIN CUGEX1 x
  ON  x.F1FILE = 'OCUSMA'
  AND x.F1PK01 = c.OKCUNO
WHERE c.OKCONO = 100
-- Whether CUGEX rows carry a company (CONO) column is not publicly verified —
-- check your own Data Lake schema before assuming partitioning behavior.
```

## 8. Audit columns

Every table carries the same audit set under its own prefix:

| Column | Meaning |
|---|---|
| `{px}RGDT` | Entry date |
| `{px}RGTM` | Entry time |
| `{px}LMDT` | Change date |
| `{px}CHNO` | Change number |
| `{px}CHID` | Changed by |

These are bookkeeping, not business data, which is why generated SQL omits them from SELECT lists. Their analytics use is change detection: filter on `LMDT` and tie-break with `CHNO` to find rows touched since the last load. For landed Data Lake objects there is a better watermark (see [extraction.md](extraction.md#incremental--deletes)). In-table `LMDT` plus `CHNO` is the fallback that works everywhere.

```sql
-- Every table carries the same audit set under its own prefix:
--   {px}RGDT entry date · {px}RGTM entry time · {px}LMDT change date
--   {px}CHNO change number · {px}CHID changed by
SELECT mm.MMITNO, mm.MMLMDT, mm.MMCHNO
FROM MITMAS mm
WHERE mm.MMCONO = 100
  AND mm.MMLMDT >= 20260101        -- change detection: LMDT, tie-broken by CHNO
-- The generated SQL on this site omits the audit columns from SELECT lists.
```

## 9. Units of measure & quantities

Balances and stock movements are stored in the item's basic unit, `UNMS` on `MITMAS`. Ordered quantities can be entered in other units. Purchase lines use the purchase unit. Comparing an ordered quantity against an on-hand balance without normalizing gives numbers in different units: close enough to look right, wrong enough to matter.

Normalize to the basic unit before any cross-table quantity arithmetic. Conversion factors live in `MITAUN`: one row per item, unit type and alternate unit, with the factor (and its multiply-or-divide form) back to the basic unit. Treat any quantity not on a balance or movement table as "unit unknown until checked against MITAUN".

```sql
-- Balances and movements are stored in the item's basic unit (UNMS on MITMAS).
-- Ordered quantities can be entered in other units — purchase lines use the
-- purchase unit — so compare quantities only after normalizing to the basic unit.
SELECT mm.MMITNO, mm.MMUNMS AS basic_unit, ib.IBORQA AS ordered_qty
FROM MPLINE ib
JOIN MITMAS mm
  ON  mm.MMITNO = ib.IBITNO
  AND mm.MMCONO = ib.IBCONO
WHERE ib.IBCONO = 100
-- IBORQA is in the purchase unit; MITBAL/MITTRA quantities are in MMUNMS.
```

## 10. Item keys: ITNO, BANO, REPN

`ITNO` is the universal item key. Every balance, order line and movement carries it. Below the item, lot-controlled stock adds `BANO` (the lot number) at the `MITLOC` grain, blank when the item is not lot-controlled. Receipts are further split by `REPN` (the receiving number). Group by the keys the question needs. Summing across lots when you meant one lot, or forgetting that non-lot items carry a blank `BANO`, skews on-hand.

The source is deliberately conservative on fashion deployments with style/SKU matrix items, where `ITNO` itself is structured. How that structure works varies by configuration, so it is not stated.

```sql
-- ITNO is the universal item key. Lot-controlled stock adds BANO at the MITLOC
-- grain (blank when the item isn't lot-controlled); receipts are further split
-- by the receiving number REPN.
SELECT ml.MLITNO, ml.MLBANO, SUM(ml.MLSTQT) AS on_hand
FROM MITLOC ml
WHERE ml.MLCONO = 100
GROUP BY ml.MLITNO, ml.MLBANO
```

## 11. Data Lake variations

Data Catalog additional properties identify the JSON paths used for record identity and variation, plus the paths and values that mean deleted or archived. Those configuration keys are not universal payload column names. Resolve them for each object, then alias the payload properties to stable bronze names before applying the example.

Whether Compass returns current, non-deleted and non-archived state depends on the object's query processing mode:

- **Analytical mode:** deduplication is done for you.
- **Transactional mode** (the mode an object gets when its Mode Configuration switch is off): no record-level deduplication. Every variation comes back as its own row.

Raw landed objects always include every variation of each record: the full change history, deletes and archives included.

So dedup before analytics: keep the highest variation per primary key and honour the delete indicator, or every updated record counts multiple times. The [extraction guide](extraction.md#incremental--deletes) turns this into a full incremental MERGE pattern.

```sql
-- Resolve each object's Data Catalog paths and indicator values first,
-- then alias those payload properties into stable bronze columns. This example
-- uses variation_number, is_deleted, and is_archived as authored aliases.
-- Compass returns current state only for analytical query processing mode;
-- transactional mode and raw landing retain every variation. Dedup before analytics:
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY MBCONO, MBWHLO, MBITNO   -- normalized business key
    ORDER BY variation_number DESC        -- normalized Variation Path value
  ) AS rn
  FROM MITBAL
) WHERE rn = 1
  AND COALESCE(is_deleted, false) = false
  AND COALESCE(is_archived, false) = false
```
