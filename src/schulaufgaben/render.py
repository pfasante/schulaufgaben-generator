import datetime
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from importlib import resources
from pathlib import Path

from schulaufgaben.problem import Worksheet


class RendererError(RuntimeError):
    """Raised when rendering the worksheet PDFs fails."""


def render(worksheet: Worksheet, output_basename: str) -> tuple[Path, Path]:
    """Render a worksheet to two PDFs: blank worksheet and Lösungen.

    Returns absolute paths (worksheet_pdf, loesungen_pdf).
    """
    typst = shutil.which("typst")
    if typst is None:
        raise RendererError(
            "typst binary not found on PATH. Install via your package manager "
            "(e.g. `dnf install typst`) or from https://typst.app/"
        )

    worksheet_pdf = Path(f"{output_basename}.pdf").resolve()
    loesungen_pdf = Path(f"{output_basename}-loesungen.pdf").resolve()

    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        # Copy templates into the working dir so `import "lib.typ"` resolves.
        templates_pkg = resources.files("schulaufgaben.templates")
        for name in ("lib.typ", "worksheet.typ", "loesungen.typ"):
            (td / name).write_text(templates_pkg.joinpath(name).read_text(encoding="utf-8"))

        data = _to_dict(worksheet)
        # The footer date can't come from Typst's `datetime.today()` because we
        # pin SOURCE_DATE_EPOCH=0 for byte-determinism (which would resolve to
        # 1970-01-01). Inject today's date here so it's still deterministic
        # within a single session but reflects reality.
        data["generated"] = datetime.date.today().isoformat()
        data_path = td / "data.json"
        data_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        env = dict(os.environ)
        # Make Typst output deterministic by pinning the embedded creation timestamp.
        env.setdefault("SOURCE_DATE_EPOCH", "0")

        # Typst joins `--root` with the value of sys.inputs.data when the template
        # uses it as a file path, so we pass a path relative to --root.
        # data.json was written into td (which is also --root), so just the basename
        # is correct here.
        _run(
            typst,
            [
                "compile",
                "--root",
                str(td),
                str(td / "worksheet.typ"),
                str(worksheet_pdf),
                "--input",
                "data=data.json",
            ],
            env=env,
        )
        _run(
            typst,
            [
                "compile",
                "--root",
                str(td),
                str(td / "loesungen.typ"),
                str(loesungen_pdf),
                "--input",
                "data=data.json",
            ],
            env=env,
        )

    return worksheet_pdf, loesungen_pdf


def _to_dict(worksheet: Worksheet) -> dict:  # type: ignore[type-arg]
    return asdict(worksheet)


def _run(typst: str, args: list[str], env: dict[str, str]) -> None:
    proc = subprocess.run(
        [typst, *args],
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RendererError(
            f"typst exited with status {proc.returncode}\n"
            f"command: {typst} {' '.join(args)}\n"
            f"stderr:\n{proc.stderr}"
        )
