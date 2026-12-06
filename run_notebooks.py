from pathlib import Path
import asyncio
import os
import sys
import nbformat
from nbclient import NotebookClient
from kyc_core import ROOT, initialize_directories

async def main():
    active_environment = Path(sys.prefix).resolve()
    supported_environments = {(ROOT / name).resolve() for name in (".venv", ".venv3146")}
    if active_environment not in supported_environments:
        raise SystemExit("Use the project .venv or .venv3146 interpreter.")
    initialize_directories()
    runtime = active_environment / "jupyter-runtime"
    runtime.mkdir(exist_ok=True)
    os.environ["JUPYTER_RUNTIME_DIR"] = str(runtime)
    os.environ["IPYTHONDIR"] = str(active_environment / "ipython")
    for name in ("garden_training.ipynb", "garden_evaluation.ipynb"):
        path = ROOT / "notebooks" / name
        print(f"Executing {path.name}", flush=True)
        notebook = nbformat.read(path, as_version=4)
        await NotebookClient(notebook, timeout=900, kernel_name="kyc-garden", resources={"metadata":{"path":str(ROOT)}}).async_execute(transport_encryption="required")
        nbformat.write(notebook, path)
        print(f"Completed {path.name}", flush=True)

if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop if os.name == "nt" else None)
