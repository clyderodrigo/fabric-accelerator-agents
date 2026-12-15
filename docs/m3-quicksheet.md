# M3 quick sheet (read this instead of the 21 KB `references/m3-reference/quirks.md`)

Distilled from `references/m3-reference/quirks.md`. Grep that file for details (`## 5. Two-char status ladders` etc.). Table and column facts always come from `references/m3-reference/tables/<table>.md`.

1. **Column names** = 2-letter table prefix + 4-letter alias. `MITMAS` has `MMITNO`, `MITBAL` has `MBITNO`, `OOLINE` has `OBITNO`: all are `ITNO` (item number). Join tables by matching aliases.
2. **CONO** (company, numeric) is on every table (`MMCONO`, `OBCONO`). Always filter `CONO = <company>` and **always join on CONO too**, or joins fan out silently.
3. **Structure**: company (`CONO`) → division (`DIVI`) → facility (`FACI`) → warehouse (`WHLO`). `MITBAL` = item per warehouse; `MITLOC` = item per location/lot (finest stock grain).
4. **Dates** are numeric `YYYYMMDD`; `0` means "no date". Convert: `CASE WHEN x = 0 THEN NULL ELSE to_date(cast(x as string),'yyyyMMdd') END`. Never `MIN`/`AVG`/`BETWEEN` on the raw number. Entry/change dates are server time (UTC in cloud).
5. **Statuses** are two-character strings `'00'`..`'99'`; compare as text carefully.
   - Order headers have lowest and highest line status (`OAORSL`/`OAORST` on `OOHEAD`; `IAPUSL`/`IAPUST` on `MPHEAD`). "Fully X" means the **lowest** status reached X. `MPLINE` also has `IBPUSL`/`IBPUST`.
   - Customer order line status digits: 2 left to allocate, 3 allocated, 4 picking list printed, 6 delivered, 7 invoiced, 9 deleted; `05` quotation, `10` preliminary, `99` completed without delivery. `46` = partly picked, partly delivered. `OBORST >= '66'` is wrong (drops `46`, `47`, `67`).
   - Delivery progress `OQPGRS` on `MHDISH` depends on direction `OQINOU`: outbound 00, 01, 02, 03, 05, 50, 90; inbound 70, 75, 90.
   - Use only status values the reference lists; otherwise do not invent meaning.
6. **Audit columns** on every table with the table prefix: `RGDT` entry date, `RGTM` entry time, `LMDT` change date, `CHNO` change number, `CHID` changed by. Use `LMDT` + `CHNO` to detect changes. Not business data.
7. **Quantities** are in the item's basic unit (`UNMS` on `MITMAS`); purchase lines use the purchase unit. Convert with `MITAUN` before comparing quantities across tables.
8. **Item keys**: `ITNO` item, `BANO` lot (blank if not lot-controlled, at `MITLOC` grain), `REPN` receiving number.
9. **Code tables**: many code lookups live in `CSYTAB`; custom fields are in `CUGEX*` tables. Only use them if the reference lists them.
10. **Data Lake** (real M3 only): records have variations; keep the highest variation per key and honour deletes (`references/m3-reference/extraction.md`). Not relevant to the simulated M3Replica.
