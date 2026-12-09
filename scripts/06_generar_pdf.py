"""
Generacion del PDF ejecutivo a partir del DOCX
==============================================
Convierte `reports/*.docx` a PDF usando Microsoft Word via COM (solo Windows).
En macOS/Linux el paso se omite con un aviso: el PDF versionado en el repo
sigue siendo valido y el DOCX es el entregable principal.

Uso:
    python scripts/06_generar_pdf.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PROYECTO_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROYECTO_DIR / "reports"
DOCX = REPORTS_DIR / "Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx"
PDF = REPORTS_DIR / "Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf"


def find_word() -> Path | None:
    """Busca WINWORD.EXE en las rutas habituales de Office."""
    for candidate in (
        Path(r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"),
        Path(r"C:\Program Files (x86)\Microsoft Office\root\Office16\WINWORD.EXE"),
    ):
        if candidate.exists():
            return candidate
    found = shutil.which("WINWORD.EXE")
    return Path(found) if found else None


def convert_with_powershell(docx: Path, pdf: Path) -> None:
    ps = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
    $doc = $word.Documents.Open('{docx}', $false, $true)
    $doc.SaveAs([ref]'{pdf}', [ref]17)
    $doc.Close()
}} finally {{
    $word.Quit()
}}
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        check=True,
        capture_output=True,
        text=True,
    )


def main() -> int:
    if not DOCX.exists():
        print(f"No existe el DOCX: {DOCX}")
        print("Ejecuta primero: python scripts/04_generar_reporte_word.py")
        return 1

    if sys.platform != "win32":
        print("Aviso: la conversion DOCX->PDF requiere Microsoft Word en Windows.")
        print(f"Se conserva el PDF existente (si lo hay): {PDF}")
        return 0

    if find_word() is None:
        print("Aviso: Microsoft Word no esta instalado; se omite la conversion a PDF.")
        print(f"El DOCX sigue disponible en: {DOCX}")
        return 0

    print(f"Convirtiendo: {DOCX.name} -> {PDF.name}")
    convert_with_powershell(DOCX, PDF)

    if not PDF.exists() or PDF.stat().st_size < 50_000:
        print("Fallo: el PDF no se genero o es demasiado pequeno.")
        return 1

    print(f"PDF generado: {PDF} ({PDF.stat().st_size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
