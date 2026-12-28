# /sync

In this layout there is no documentation to sync with the model: the index is built from the user's own tree, and
the status command rebuilds an index that is missing or stale (the hub's section "The status command"). So `/sync`
runs the status command:

```bash
python3 magpie-agent/gen/status.py --personal    # without --personal by the first paragraph of the hub's section
```

Tell the user what it prints as the hub's status section says (a plain sentence and the line as printed), and follow
each line. A FAILED line of a build that ran out of time, or was interrupted twice in a row, names its retry command
(`--retry`); any other FAILED line names its error: say so, and fix the cause before a rerun. A NOT BUILT line: rerun
the status command, which builds it.

What `/sync` does not do:
- update this repository: that is `/magpie-update`;
- refresh the R package clones: the `clones` line and `python3 magpie-agent/gen/pins.py` say when they are behind, and
  cloning needs the network, so run the clone scripts only when the user asks;
- pull, fetch or change the model checkout, or fetch its input data.
