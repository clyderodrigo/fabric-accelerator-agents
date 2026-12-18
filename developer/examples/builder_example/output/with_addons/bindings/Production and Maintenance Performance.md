# Bindings read from the generated PBIR: Production and Maintenance Performance

Source: `visual.json` files of the report folder (not the layout mock). Cards, slicers and buttons are summarised at the end.


## Execute - Scrap Rate

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| Scrap Rate by Item Group | clusteredBarChart | Item[Item Group] | [Scrap Rate] | - | true |
| Schedule Adherence by Facility Name | clusteredBarChart | Facility[Facility Name] | [Schedule Adherence] | - | true |
| Item Group detail | table | columns: Item[Item Group] | [Scrap Rate], [Schedule Adherence] | - | - |

## Plan - Schedule Adherence

| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |
|---|---|---|---|---|---|
| Schedule Adherence by Week | lineChart | Calendar[Week] | [Schedule Adherence] | - | false |
| Schedule Adherence by Item Group | clusteredBarChart | Item[Item Group] | [Schedule Adherence] | - | true |
| Item Group detail | table | columns: Item[Item Group] | [Schedule Adherence] | - | - |

Cards: 5 (each bound to one measure); slicers: 5.
