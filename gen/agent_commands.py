"""The commands this repository's scripts print, each in the one form the hub uses: from the model root (the folder that
holds main.gms), with this repository at magpie-agent/ in it. Every script that names a command takes it from here."""
import shlex
from pathlib import Path

AGENT_FOLDER = "magpie-agent"


def agent_command(script: str, *args: str) -> str:
    """`python3 magpie-agent/<script> <args>`: a script of this repository, run from the model root."""
    return " ".join(["python3", f"{AGENT_FOLDER}/{script}", *args])


def exact_command(repo: Path, root: Path, script: str, *args) -> str:
    """The command for this checkout, ready to run from the model root `root`: a Path argument is written from there
    when it lies in it. Where this repository (`repo`) is not magpie-agent/ in it, its own path, and --magpie-root ."""
    repo, root = Path(repo).resolve(), Path(root).resolve()
    words = [str(a.resolve().relative_to(root) if root in a.resolve().parents else a.resolve()) if isinstance(a, Path)
             else str(a) for a in args]
    if (root / AGENT_FOLDER).resolve() == repo:            # the folder itself, or a link to it (gen/model_root.py)
        return " ".join([agent_command(script), *map(shlex.quote, words)])
    return " ".join(["python3", shlex.quote(f"{repo}/{script}"), "--magpie-root", ".", *map(shlex.quote, words)])


STATUS_CMD = agent_command("gen/status.py")
RETRY_CMD = agent_command("gen/status.py", "--retry")
PINS_CMD = agent_command("gen/pins.py")
PINS_RUN_CMD = agent_command("gen/pins.py", "--run", "<run-folder>")
CLONE_CMD = agent_command("preproc/scripts/clone_packages.py")
M4_SYNC_CMD = agent_command("gen/sync_magpie4_clone.py")
HOOK_CMD = agent_command("tools/context_hook.py")
AGENT_GIT = f"git -C {AGENT_FOLDER}"                   # git on this repository; plain git there is the model's
