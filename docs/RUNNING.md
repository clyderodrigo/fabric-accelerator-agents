# Running the builder (flash-class models)

## One-time
1. `az login`, then `scripts/doctor.sh` (or `.ps1`). Versions and the MCP list are in `docs/TOOLING.md`. Install what it reports missing: `pip install -r requirements.txt` (Fabric CLI), then `npm install` (for the report validator `powerbi-report-author`, run `npm install` in the project folder: Node 20+, installed locally from `package.json`, nothing global). The Microsoft Learn MCP (`microsoft-learn`) needs no token.
2. Open `FABRIC-BUILDER.html`, set the options, export to `BUILD-CONFIG/CONFIG.json`.
3. opencode only: `export FABRIC_TOKEN=$(scripts/fabric-token.sh)` (PowerShell: `$env:FABRIC_TOKEN = ./scripts/fabric-token.ps1`). Tokens last about an hour.
4. Pick the model in your tool (a DeepSeek-class flash model or better works; the prompts are written for small models). Agents are set to temperature 0.1 in `.opencode/agents/`.

## Always dry run first
Ask the orchestrator: "Run the build as a dry run." Nothing is sent to Fabric; files appear in `REQUIREMENT-PROFILING/` and `build-output/`. Review them, then run again without "dry run". For a clean live run start a new run: `python scripts/runlog.py start --new` (the dry run is archived into `RUN-ARCHIVE.zip`).

## Runs
- Each build configuration is a timestamped run. Unchanged `CONFIG.json` resumes the current run; a changed one archives it and starts fresh. Archiving moves `build-output/` and the generated `REQUIREMENT-PROFILING/` files into the single `RUN-ARCHIVE.zip` at the project root (entries `<id>/build-output/...`, `<id>/REQUIREMENT-PROFILING/...`); the launcher's "New build" action does this and then profiles. `python scripts/runlog.py list` shows past runs, and `finish --archive` (launcher "Finish run") also archives the live output and catalogue. The zip is a backup only: agents never open it or search it for context. Manual restore: `mkdir restore && tar -xf RUN-ARCHIVE.zip -C restore "<id>/*"` (on Windows use `C:\Windows\System32\tar.exe`; the GNU `tar` in Git Bash cannot read zip files). An old `runs/` folder is converted once with `python scripts/runlog.py migrate`.
- `python scripts/progress.py` prints the current pipeline line once. The full timestamped log is `build-output/run.log`.

## Stage by stage (best for small context windows)
A fresh session per stage keeps context small. The state file (`build-output/state.json`) carries ids between stages. Examples (opencode; for Claude Code use `claude -p "..."`):

```
opencode run --agent requirement-profiler "Run the requirement profiler"
   -> review REQUIREMENT-PROFILING/[AP] ... .html, then approve
opencode run --agent orchestrator "Bootstrap workspaces and folders, then run m3-replica-builder"
opencode run --agent data-engineer "Build the data engineering layer"
opencode run --agent semantic-modeller "Build the semantic model"
opencode run --agent report-builder "Build the report"
opencode run --agent data-agent-builder "Build the data agent"
```

After each stage: `python scripts/check_build.py <profiling|replica|engineering|model|report|agent>`. Fix every ERROR it prints, then continue.

## If a stage fails
- Read the last error. Re-run the same stage; finished steps are skipped from the state file, `create-item` is idempotent.
- Never delete items to "retry".
- User decisions (planning gate, capacity) are kept in `state.json` under `decisions.*` and are not asked again on resume. Stored ids are re-checked with `fabric_api.py verify <key>` before use.
- Items marked "(verify)" in `docs/fabric-cheatsheet.md` or agent files are undocumented APIs. If they fail, do the portal step the agent prints.

## Token-saving tips
- Keep `.claude/skills-extra/` out of `.claude/skills/` unless needed.
- Use the templates; do not let the model write TMDL, PBIR or pipeline JSON freehand.
- Ask for short status replies; the files are the output.
