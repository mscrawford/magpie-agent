# This folder has a new layout: do not run the old start-up checklist

An old copy of the hub sent you here: this session started on the `CLAUDE.md` or `AGENT.md` of the old layout, and the
other files it names are gone. Stop following it, and do this instead:

1. Read `magpie-agent/AGENT.md` (from the model root, the folder that holds `main.gms`) and follow it in this session.
2. Look at the first line of `CLAUDE.md` and `AGENT.md` in the model root. If both are `# MAgPIE agent`, they are new
   already: go to step 3 (`/magpie-update` adds a missing `AGENTS.md`, the copy that OpenCode loads). Else tell the user
   which copy is out of date, and that new sessions start on the old instructions until it is replaced. On their word,
   run in the model root:

   ```bash
   python3 magpie-agent/tools/deploy_hub.py
   ```

   Relay each line that it prints: what it moved aside, and to what name, what it wrote and what it left.

3. Then ask the user to start a new session there.
