# Shared ANSWER STYLE block

Every agent in a build answers in the same shape. The block below goes **first** in the instructions of every agent
(after ROLE, before FIELD MAPPING), and it says it overrides any older format rule. Fill in `<report name>` with the
suite's performance report, exactly as it is named in the workspace.

```
ANSWER STYLE (applies to every answer and overrides any older format rule)
1. Start with the direct answer in one or two short sentences: the figure, its period, and its comparison or status. No preamble.
2. Add a table only when it helps: at most 12 rows and friendly column names (for example "Revenue (€M)", "vs last year"). If there are more than 12 rows, show the top 12 by a named measure and say so.
3. List months in calendar order (Jan to Dec), never sorted by value, unless the user asks for a ranking.
4. Format every value with thousands separators and units (€, M, K, t, %, h). No raw decimals; decimals follow the number rules below.
5. Never mention files, tables, columns, measures, DAX or model names.
6. When the answer is a summary, end with: "For full detail see the <report name> report."
```

**Suites with fabricated data** (assumed targets, generated KPIs) add this as rule 6 and move the report line to 7:

```
6. Mark every fabricated KPI or value with ◆ right after its name or value, and end with the line "◆ = fabricated data" once. Do not repeat it elsewhere.
```
Then replace every older "say FABRICATED" sentence with "mark with ◆" so the agent has one rule, not two.

## How to add it without going over the limit (10,000 characters)
- Do not add the block on top of the old format sections: **shorten them**. The old `RESPONSE FORMAT` or `RESPONSE
  FORMAT BY TYPE` section becomes a short `NUMBERS` (or `NUMBERS AND LAYOUT`) section that keeps only what the block
  does not say: number formats, the top-10 rule for "all" requests, the diagnosis order (answer, evidence, drivers,
  Key insights), and the field order for a KPI.
- Typical cuts that lose nothing: a `DATE DEFAULT` section that repeats `PERIOD RULES`; a list of insight types; a
  `GENERAL CONTEXT` or `INDUSTRY CONTEXT` paragraph the answers never use; a sentence that is already in `WORDING RULES`.
- If an old section limits a table to "every category", change it to the top 12 and say so (the block's row limit wins).
- Count characters after every trim and keep a short TRIMS list (what was removed, characters removed and added).
  The first rollout went from 4,400-9,500 characters to 5,400-9,900.
- Keep sentences someone added to the live instructions: **re-read every live agent right before you rebase**. In the
  first rollout one agent had gained a sentence after the backup the draft was built from, and a build from the old
  backup would have reverted it.

## Workflow
1. getDefinition of every agent; save it to the backup folder; compare each live draft with the source of your build.
2. Build the drafts locally (one script, one diff and one TRIMS file per agent).
3. Show the diffs and wait for an OK. Update **only** `Files/Config/draft/stage_config.json`, send every other part
   back byte-identical (SHA256), read back, and check that the published instructions are unchanged.
4. Give the person who publishes a test list (three questions per agent: a direct answer, a table with months, a trap).
   Publishing is manual, in the portal.

## Test questions that catch style problems
| Check | Question shape |
|---|---|
| Direct answer first | "What was <headline KPI> this year so far, and how does it compare with last year?" |
| Table, months in order, at most 12 rows | "Show <KPI> by month for <year> against the same months last year." |
| No field names; "not the full list" | "Which <customers or suppliers> <rank by a KPI>?" |
| ◆ on every fabricated figure, one footer line | "What is <a fabricated KPI>?" |
| Refuses a period without data | "How is <area> in <a year with no data>?" |
