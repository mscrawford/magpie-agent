<!--
Declare the evidence tier first: it tells the reviewer how much scrutiny is owed before they read the argument.
A persuasive description is not evidence; the commands below are what a reviewer acts on.
-->

## Tier

Pick one.

- [ ] **A: mechanically verified.** A tool in `tools/` or a generator's self-test shows the problem, and the change
      follows from its output.
- [ ] **B: re-derived from source.** Read in the MAgPIE code or a pinned package clone this session. Every claim
      below carries a `file:line`.
- [ ] **C: judgment.** Wording, structure, or a claim no tool or code line settles. Say so; do not present a C as a B.

## What changes

Files touched (`rules/`, `commands/`, `tools/`, `gen/`, the hub, other):

**Before** (verbatim, or the current behaviour):
```
```

**After** (verbatim, or the new behaviour):
```
```

## Why the current version is wrong

State what the code does, with a `file:line` (model files from the model root, `modules/...`; package files as
`<package>/R/<file>.R:<line>`; this repository's files by their path here). For Tier C, give the argument instead.
One problem, or one class of problem, per pull request.

## Commands the reviewer can re-run

```bash
# from the magpie-agent/ folder

# the self-test of each tool or generator the change touches, for example:
#   python3 gen/gams_index/build.py --self-test
#   python3 gen/status.py --self-test
#   python3 gen/pins.py --self-test
#   python3 tools/notes.py --self-test

# the problem, before and after:
```

<details><summary>Expected output</summary>

```
```
</details>

## Checklist

- [ ] `python3 tools/check_local_paths.py --untracked` passes (tracked files and untracked ones git does not ignore).
- [ ] No absolute local path, secret, credential or private data in the diff, the commit messages or this
      description. This repository is public. Use `<magpie-root>`, `~` or a relative path.
- [ ] The hub governs rules and commands. This change agrees with `AGENT.md`, or it changes `AGENT.md` too and asks
      for that change to be reviewed on its own.
- [ ] If `AGENT.md` changed: the copies in the model root (`AGENT.md`, `CLAUDE.md`, `AGENTS.md`) are redeployed
      from the commit (`python3 magpie-agent/tools/deploy_hub.py`).
- [ ] No fact about the model tree (a module number, symbol name, default) written into the hub or a rule file;
      those come from the index and the code.
- [ ] Every claim was re-derived this session, not recalled or taken from another agent's report.

## For the reviewer

**A:** run the commands and check the output. **B:** run them, then open one cited `file:line` yourself.
**C:** read the argument; the commands will not settle it.
