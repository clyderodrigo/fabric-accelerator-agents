# Bindings read from the generated PBIR: Sales and Customer Scorecard x Performance

Source: `visual.json` files of the report folder (not the layout mock). Cards, slicers and buttons are summarised at the end.


## Customers - Top 10 Share %

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| Contribution to Growth % by Product Group | clusteredBarChart | Product[ProductGroup] | [Contribution to Growth %] | - | true |
| Contribution to Growth % by Customer Name | clusteredBarChart | Customer[CustomerName] | [Contribution to Growth %] | - | true |
| Customer Name detail | table | columns: Customer[CustomerName] | [Contribution to Growth %], [Revenue at Risk TD], [Revenue TD] | - | - |
| Revenue TD by Customer Segment | clusteredBarChart | Customer[Country] | [Revenue TD] | - | true |
| Revenue at Risk TD by Region | clusteredBarChart | Customer[SalesRegion] | [Revenue at Risk TD] | - | true |

## Deliver - OTIF %

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| In-full % by Region | clusteredBarChart | Customer[SalesRegion] | [In-full %] | - | true |
| OTIF % by Month | lineChart | Calendar[Month] | [OTIF %] | - | false |
| Warehouse Name detail | table | columns: Warehouse[WarehouseName] | [OTIF %], [On-time %], [In-full %], [Average Days Late] | - | - |
| Average Days Late by Product Group | clusteredBarChart | Product[ProductGroup] | [Average Days Late] | - | true |
| On-time % by Warehouse Name | clusteredBarChart | Warehouse[WarehouseName] | [On-time %] | - | true |

## Sales and Customer Scorecard

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| sparkline | sparkline | Calendar[Month] | [Revenue at Risk TD], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [On-time %], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Avg Price TD], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Open Order Backlog], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Volume Effect], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Average Days Late], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Price Effect], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [In-full %], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [Orders TD], [Latest] | false | false |
| sparkline | sparkline | Calendar[Month] | [OTIF %], [Latest] | false | false |

## Grow - Revenue TD

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| Price Effect by Order Type | clusteredBarChart | OrderType[OrderType] | [Price Effect] | - | true |
| Volume TD by Product Group | clusteredBarChart | Product[ProductGroup] | [Volume TD] | - | true |
| Product Group detail | table | columns: Product[ProductGroup] | [Revenue TD], [Volume TD], [Avg Price TD], [Price Effect] | - | - |
| Revenue TD by Month | lineChart | Calendar[Month] | [Revenue TD] | - | false |
| Avg Price TD by Region | clusteredBarChart | Customer[SalesRegion] | [Avg Price TD] | - | true |

Cards: 44 (each bound to one measure); slicers: 10.
