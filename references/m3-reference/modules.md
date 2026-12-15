# Infor M3 Reference - Modules

Source: https://summit-bi.com/resources/m3-reference (module pages) · Verified September 2026

Nine functional areas. Each lists its tables and programs. Table and program links point to the A-Z catalogues.

| Module | Description | Tables | Programs | Business-problem map |
|---|---|---|---|---|
| Items & Product Data | The item master and the product data every balance, order and movement points back to | 4 | 3 | - |
| Inventory & Warehouse | Warehouse and location balances, lot records, stock transactions and the warehouse master | 6 | 5 | Inventory & Working Capital |
| Customer Orders | Customer orders from header through line, plus the customer master on the sell side of order-to-cash | 3 | 7 | - |
| Deliveries | Delivery documents and shipment records between order lines and the customer | 4 | 3 | Customer Service & Fulfillment |
| Purchasing | Purchase orders and the supplier master across the procure-to-pay cycle | 4 | 7 | Procurement & Supply |
| Manufacturing | Manufacturing orders, product structures and routings that define how items are made | 5 | 4 | Manufacturing & Production |
| Planning | Order proposals and planning records that translate demand into planned supply | 1 | 1 | Demand Planning & Forecasting |
| Finance | General ledger and subledger records the supply-chain tables post into | 3 | 3 | - |
| Foundation | The company/division/facility structure and the generic code tables (CSYTAB) shared by every module | 3 | 3 | - |

## Items & Product Data

- **Tables (master):** [MITAUN](tables/index.md), [MITFAC](tables/index.md), [MITMAS](tables/index.md), [MITPOP](tables/index.md)
- **Programs:** MMS001 (Interactive), MMS025MI (API), MMS200MI (API)

## Inventory & Warehouse

- **Tables, master:** [MILOMA](tables/index.md), [MITWHL](tables/index.md)
- **Tables, balance:** [MITBAL](tables/index.md), [MITLOC](tables/index.md)
- **Tables, transaction:** [MITALO](tables/index.md), [MITTRA](tables/index.md)
- **Programs:** MMS002 (Interactive), MMS060 (Interactive), MMS850MI (API), MWS068 (Interactive), MWS070 (Interactive)

## Customer Orders

- **Tables, master:** [OCUSMA](tables/index.md)
- **Tables, transaction:** [OOHEAD](tables/index.md), [OOLINE](tables/index.md)
- **Programs:** CRS100 (Interactive), CRS610 (Interactive), CRS610MI (API), OIS100 (Interactive), OIS100MI (API), OIS101 (Interactive), OIS300 (Interactive)

## Deliveries

- **Tables, transaction:** [MHDISH](tables/index.md), [MHDISL](tables/index.md), [ODHEAD](tables/index.md), [ODLINE](tables/index.md)
- **Programs:** MWS410 (Interactive), MWS420 (Interactive), OIS180 (Interactive)

## Purchasing

- **Tables, master:** [CIDMAS](tables/index.md), [MPAGRH](tables/index.md)
- **Tables, transaction:** [MPHEAD](tables/index.md), [MPLINE](tables/index.md)
- **Programs:** CRS620 (Interactive), PPS100 (Interactive), PPS200 (Interactive), PPS200MI (API), PPS220 (Interactive), PPS300 (Interactive), PPS535 (Interactive)

## Manufacturing

- **Tables, master:** [MPDHED](tables/index.md), [MPDMAT](tables/index.md)
- **Tables, transaction:** [MWOHED](tables/index.md), [MWOMAT](tables/index.md), [MWOOPE](tables/index.md)
- **Programs:** PDS001 (Interactive), PDS002 (Interactive), PMS100 (Interactive), PMS100MI (API)

## Planning

- **Tables, transaction:** [MITPLO](tables/index.md)
- **Programs:** MMS080 (Interactive)

## Finance

- **Tables, transaction:** [FGLEDG](tables/index.md), [FPLEDG](tables/index.md), [FSLEDG](tables/index.md)
- **Programs:** APS200 (Interactive), ARS200 (Interactive), GLS200 (Interactive)

## Foundation

- **Tables, master:** [CFACIL](tables/index.md), [CMNDIV](tables/index.md)
- **Tables, codes:** [CSYTAB](tables/index.md)
- **Programs:** CRS008 (Interactive), CRS175MI (API), MNS100 (Interactive)
