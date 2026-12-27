# This folder has a new layout: do not run the old start-up checklist

An old copy of the hub sent you here: this session started on the `CLAUDE.md` or `AGENT.md` of the old layout, and the
other files it names are gone. Stop following it, and do this instead:

1. Read `magpie-agent/AGENT.md` (from the model root, the folder that holds `main.gms`) and follow it in this session.
2. Look at the first line of `CLAUDE.md` and `AGENT.md` in the model root. If both are `# MAgPIE agent`, they are new
   already: go to step 3. Else tell the user which copy is out of date, and that new sessions start on the old
   instructions until it is replaced. A line of the user's own in a copy is lost with it: ask first. On their word, run in the model root:

   ```bash
   for f in AGENT.md CLAUDE.md; do if [ -L "${f}" ] && git -C magpie-agent show HEAD:AGENT.md | cmp -s - "${f}"; then echo "${f}: a link to the hub: left as it is"; elif git -C magpie-agent show HEAD:AGENT.md > "${f}.new"; then mv "${f}.new" "${f}" && echo "${f}: deployed"; else rm -f "${f}.new"; echo "${f}: not deployed, left as it was"; fi; done
   ```

3. Then ask the user to start a new session there.
