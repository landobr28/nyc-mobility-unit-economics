"""
Generador de Documento Ejecutivo en Word (.docx) — Proyecto Modulo 1
===================================================================
Construye un archivo .docx nativo compatible con Microsoft Word (OOXML)
con portada ejecutiva, tablas estilizadas, recuadros de hallazgos y
las 6 graficas de alta resolucion incrustadas, sin pegar codigo crudo.
"""

from pathlib import Path
from xml.sax.saxutils import escape
import json
import zipfile
import pandas as pd
from PIL import Image

PROYECTO_DIR = Path(__file__).resolve().parents[1]
TABLES_DIR = PROYECTO_DIR / "outputs" / "tables"
CHARTS_DIR = PROYECTO_DIR / "outputs" / "charts"
REPORTS_DIR = PROYECTO_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
OUT_DOCX = REPORTS_DIR / "Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx"


class DocxBuilder:
    """Constructor OOXML ligero para generar reportes Word ejecutivos."""

    def __init__(self) -> None:
        self.body_parts: list[str] = []
        self.images: list[tuple[str, bytes]] = []  # (rId, png_bytes)
        self._img_counter = 0

    def add_page_break(self) -> None:
        self.body_parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def add_spacer(self, pt_after: int = 6) -> None:
        sz = pt_after * 20
        self.body_parts.append(f'<w:p><w:pPr><w:spacing w:before="0" w:after="{sz}"/></w:pPr></w:p>')

    def add_paragraph(
        self,
        text: str,
        bold: bool = False,
        italic: bool = False,
        size_pt: float = 10.5,
        color: str = "1E293B",
        align: str = "left",
        space_before: int = 0,
        space_after: int = 120,
    ) -> None:
        jc = f'<w:jc w:val="{align}"/>' if align != "left" else ""
        sz = int(size_pt * 2)
        b_xml = "<w:b/>" if bold else ""
        i_xml = "<w:i/>" if italic else ""
        self.body_parts.append(
            f'<w:p><w:pPr>{jc}<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="276" w:lineRule="auto"/></w:pPr>'
            f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>{b_xml}{i_xml}'
            f'<w:color w:val="{color}"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_rich_paragraph(self, segments: list[tuple[str, bool]], space_after: int = 120) -> None:
        """Permite mezclar segmentos normales y en negrita dentro de un mismo parrafo."""
        runs = []
        for txt, is_bold in segments:
            b_xml = "<w:b/>" if is_bold else ""
            runs.append(
                f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>{b_xml}'
                f'<w:color w:val="1E293B"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(txt)}</w:t></w:r>'
            )
        self.body_parts.append(
            f'<w:p><w:pPr><w:spacing w:before="0" w:after="{space_after}" w:line="276" w:lineRule="auto"/></w:pPr>'
            + "".join(runs)
            + "</w:p>"
        )

    def add_bullet(self, lead_bold: str, rest: str) -> None:
        runs = (
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/>'
            '<w:color w:val="1E3A8A"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
            f'<w:t xml:space="preserve">•  {escape(lead_bold)}</w:t></w:r>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>'
            '<w:color w:val="1E293B"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(rest)}</w:t></w:r>'
        )
        self.body_parts.append(
            '<w:p><w:pPr><w:ind w:left="360" w:hanging="180"/>'
            '<w:spacing w:before="0" w:after="90" w:line="264" w:lineRule="auto"/></w:pPr>'
            + runs
            + "</w:p>"
        )

    def add_h1(self, text: str) -> None:
        self.body_parts.append(
            '<w:p><w:pPr><w:keepNext/>'
            '<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="1E3A8A"/></w:pBdr>'
            '<w:spacing w:before="260" w:after="140"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/>'
            '<w:color w:val="1E3A8A"/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_h2(self, text: str) -> None:
        self.body_parts.append(
            '<w:p><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="90"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/>'
            '<w:color w:val="0F766E"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_callout(self, title: str, body: str, fill: str = "EFF6FF", border: str = "1E3A8A") -> None:
        self.body_parts.append(
            '<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
            '<w:tblBorders>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border}"/>'
            '<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
            '</w:tblBorders>'
            '<w:tblCellMar><w:top w:w="140" w:type="dxa"/><w:bottom w:w="140" w:type="dxa"/>'
            '<w:left w:w="200" w:type="dxa"/><w:right w:w="180" w:type="dxa"/></w:tblCellMar>'
            '</w:tblPr><w:tr><w:tc><w:tcPr>'
            f'<w:tcW w:w="9360" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
            '</w:tcPr>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="60"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/>'
            f'<w:color w:val="{border}"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(title)}</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="264" w:lineRule="auto"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>'
            '<w:color w:val="1E293B"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(body)}</w:t></w:r></w:p>'
            '</w:tc></w:tr></w:tbl>'
        )
        self.add_spacer(6)

    def add_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int] | None = None) -> None:
        n_cols = len(headers)
        total_w = 9360  # 6.5 inches in twips
        if col_widths is None:
            col_widths = [total_w // n_cols] * n_cols

        grid_cols = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
        header_cells = []
        for idx, h in enumerate(headers):
            header_cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>'
                '<w:shd w:val="clear" w:color="auto" w:fill="1E3A8A"/></w:tcPr>'
                '<w:p><w:pPr><w:spacing w:before="40" w:after="40"/></w:pPr>'
                '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/>'
                '<w:color w:val="FFFFFF"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(str(h))}</w:t></w:r></w:p></w:tc>'
            )
        rows_xml = [f'<w:tr><w:trPr><w:tblHeader/></w:trPr>{"".join(header_cells)}</w:tr>']

        for r_idx, row in enumerate(rows):
            bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
            is_total = str(row[0]).strip().upper() == "TOTAL"
            if is_total:
                bg = "E2E8F0"
            cells = []
            for c_idx, val in enumerate(row):
                b_tag = "<w:b/>" if (c_idx == 0 or is_total) else ""
                cells.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{col_widths[c_idx]}" w:type="dxa"/>'
                    f'<w:shd w:val="clear" w:color="auto" w:fill="{bg}"/></w:tcPr>'
                    '<w:p><w:pPr><w:spacing w:before="35" w:after="35"/></w:pPr>'
                    f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>{b_tag}'
                    '<w:color w:val="0F172A"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'
                    f'<w:t xml:space="preserve">{escape(str(val))}</w:t></w:r></w:p></w:tc>'
                )
            rows_xml.append(f'<w:tr>{"".join(cells)}</w:tr>')

        self.body_parts.append(
            f'<w:tbl><w:tblPr><w:tblW w:w="{total_w}" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
            '<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
            '<w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'
            f'</w:tblPr><w:tblGrid>{grid_cols}</w:tblGrid>{"".join(rows_xml)}</w:tbl>'
        )
        self.add_spacer(6)

    def add_image(self, img_path: Path, caption: str, width_in: float = 6.35) -> None:
        self._img_counter += 1
        r_id = f"rIdImg{self._img_counter}"
        with Image.open(img_path) as im:
            w_px, h_px = im.size
        cx = int(width_in * 914400)
        cy = int(cx * (h_px / w_px))
        self.images.append((r_id, img_path.read_bytes()))

        self.body_parts.append(
            '<w:p><w:pPr><w:jc w:val="center"/><w:keepNext/><w:spacing w:before="100" w:after="40"/></w:pPr>'
            '<w:r><w:drawing>'
            '<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/>'
            '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{self._img_counter}" name="Grafica_{self._img_counter}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:nvPicPr>'
            f'<pic:cNvPr id="{self._img_counter}" name="{escape(img_path.name)}"/>'
            '<pic:cNvPicPr/>'
            '</pic:nvPicPr>'
            '<pic:blipFill>'
            f'<a:blip r:embed="{r_id}"/>'
            '<a:stretch><a:fillRect/></a:stretch>'
            '</pic:blipFill>'
            '<pic:spPr>'
            f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            '</pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic>'
            '</wp:inline></w:drawing></w:r></w:p>'
        )
        self.add_paragraph(caption, italic=True, size_pt=9.0, color="475569", align="center", space_after=140)

    def save(self, out_path: Path) -> None:
        content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

        rels_root = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

        doc_rels_items = []
        for idx, (r_id, _) in enumerate(self.images, start=1):
            doc_rels_items.append(
                f'<Relationship Id="{r_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{idx}.png"/>'
            )
        doc_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(doc_rels_items)
            + "</Relationships>"
        )

        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document '
            'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            '<w:body>'
            + "".join(self.body_parts)
            + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
              '<w:pgMar w:top="1152" w:right="1152" w:bottom="1152" w:left="1152" w:header="720" w:footer="720" w:gutter="0"/>'
              '</w:sectPr></w:body></w:document>'
        )

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", rels_root)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            zf.writestr("word/document.xml", document_xml)
            for idx, (_, img_bytes) in enumerate(self.images, start=1):
                zf.writestr(f"word/media/image{idx}.png", img_bytes)


def build_report() -> None:
    bit = pd.read_csv(TABLES_DIR / "01_bitacora_limpieza.csv")
    res = pd.read_csv(TABLES_DIR / "02_resumen_unit_economics.csv")
    uvl = pd.read_csv(TABLES_DIR / "03_uber_vs_lyft.csv")
    aero = pd.read_csv(TABLES_DIR / "07_aeropuertos_economica.csv")
    dist = pd.read_csv(TABLES_DIR / "08_curva_distancia.csv")
    prop = pd.read_csv(TABLES_DIR / "09_propinas_comparables.csv")
    pca_var = pd.read_csv(TABLES_DIR / "13_pca_varianza.csv")
    pca_cargas = pd.read_csv(TABLES_DIR / "14_pca_cargas.csv")
    pca_meta = json.loads((TABLES_DIR / "13_pca_resumen.json").read_text(encoding="utf-8"))
    tfinal_res = pd.read_csv(TABLES_DIR / "16_resumen_t_final.csv").set_index("metrica")["valor"]
    diccionario = pd.read_csv(TABLES_DIR / "17_diccionario_t_final.csv")

    doc = DocxBuilder()

    # ---------------- PORTADA ----------------
    doc.add_spacer(40)
    doc.add_paragraph("DIPLOMADO EN CIENCIA DE DATOS  |  PROYECTO FINAL — MÓDULO 1", bold=True, size_pt=11.0, color="0F766E", space_after=140)
    doc.add_paragraph(
        "Estrategia Competitiva, Unit Economics y Pricing en la Movilidad Urbana de Nueva York (Q3 2026)",
        bold=True,
        size_pt=24.0,
        color="1E3A8A",
        space_after=160,
    )
    doc.add_paragraph(
        "Auditoría, limpieza, análisis exploratorio de datos (EDA) y dashboard ejecutivo sobre 72.64 millones de viajes de Yellow Taxi, Green Taxi y plataformas de aplicación (Uber y Lyft).",
        size_pt=12.5,
        color="475569",
        space_after=260,
    )
    doc.add_callout(
        "Ficha Técnica del Proyecto",
        "Periodo analizado: 1 de julio al 30 de septiembre de 2026 (Q3 2026)  |  "
        "Fuente oficial: NYC Taxi & Limousine Commission (TLC)  |  "
        "Volumen procesado: 73,273,894 registros crudos -> 72,641,491 viajes limpios (99.14% retenido)  |  "
        "Stack técnico: Python 3.13, DuckDB, Parquet, Pandas, Matplotlib, Seaborn y Bokeh.",
        fill="F8FAFC",
        border="1E3A8A",
    )
    doc.add_spacer(12)
    doc.add_paragraph("Autor: Orlando Bárcena Romero", bold=True, size_pt=11.5, color="0F172A")
    doc.add_paragraph("Repositorio: github.com/landobr28/nyc-mobility-unit-economics", size_pt=10.0, color="475569")
    doc.add_spacer(20)
    doc.add_paragraph("Entregable Ejecutivo — Diciembre 2026", bold=True, size_pt=10.5, color="64748B")
    doc.add_page_break()

    # ---------------- RESUMEN EJECUTIVO ----------------
    doc.add_h1("Resumen Ejecutivo")
    doc.add_paragraph(
        "Durante el tercer trimestre de 2026, el ecosistema de movilidad regulada en la ciudad de Nueva York movilizó 72.64 millones de viajes válidos y generó un gasto total de pasajeros de $2,473.91 millones de dólares (USD). Lejos de ser un estudio descriptivo convencional, este proyecto aborda el mercado desde la óptica de Unit Economics, eficiencia operativa y estrategia de pricing."
    )
    doc.add_callout(
        "5 Hallazgos Estratégicos de Mayor Impacto Financiero",
        "1) Hegemonía de Apps: Uber y Lyft concentran 85.86% de los viajes y 87.23% del gasto ($2,158.04M), dominando los distritos periféricos mientras Yellow Taxi depende en 87.41% de Manhattan.  "
        "2) Estrategia de Take Rate (Lyft vs Uber): Aunque Uber lidera en volumen (72.80%), Lyft captura un Take Rate superior (24.26% vs 22.01% sobre tarifa base) y mayor margen bruto por viaje ($6.39 vs $6.18).  "
        "3) Paradoja Horaria: La hora pico (18:00h) genera congestión severa y menor pago al conductor ($62.77/h), mientras que la madrugada (04:00h) maximiza el ingreso por hora ocupada ($77.22/h, +26.9% frente al valle de las 16:00h) y eleva el Take Rate a 25.52%.  "
        "4) Poder de Pricing en Aeropuertos: JFK y LaGuardia representan solo 4.27% de los viajes pero generan $277.09M (11.20% del mercado). En JFK, las apps cobran $103.46 promedio frente a $79.07 del taxi (+30.8% de prima).  "
        "5) Brecha de Propinas y Elasticidad por Distancia: En pagos con tarjeta, 91.33% de los viajes en Yellow Taxi dejan propina (22.21% del fare) frente a apenas 19.22% en apps (4.56%). Además, las apps capturan su mayor Take Rate (36.24%) en viajes menores a 1 milla, pero pierden ventaja competitiva frente al taxi en recorridos de más de 20 millas.",
        fill="EFF6FF",
        border="1E3A8A",
    )

    # ---------------- SECCION 1 ----------------
    doc.add_h1("1. Planteamiento del Problema y Adquisición de Datos")
    doc.add_h2("1.1 Objetivo de Negocio")
    doc.add_paragraph(
        "El mercado de transporte bajo demanda enfrenta presión simultánea por congestión urbana, nuevos peajes regulatorios (CBD Congestion Fee) y competencia entre flotas tradicionales reguladas por taxímetro y plataformas digitales con pricing dinámico. Este estudio busca responder cuatro preguntas ejecutivas:"
    )
    doc.add_bullet("Competitividad y cobertura: ", "¿Cómo se distribuye la cuota de mercado y el valor económico entre Yellow Taxi, Green Taxi, Uber y Lyft por distrito y zona?")
    doc.add_bullet("Unit Economics de plataforma: ", "¿Qué porcentaje de la tarifa retiene cada aplicación (Take Rate) frente al pago al conductor y cómo varía según la distancia del viaje?")
    doc.add_bullet("Eficiencia horaria y congestión: ", "¿En qué franjas horarias se maximiza la rentabilidad por hora ocupada frente al volumen bruto de demanda?")
    doc.add_bullet("Palancas de recuperación y pricing: ", "¿Dónde existen ventajas de precio aprovechables (aeropuertos y recorridos largos) y cómo impacta el comportamiento de propinas?")

    doc.add_h2("1.2 Fuente Oficial, Cobertura y Gobernanza")
    doc.add_rich_paragraph([
        ("Fuente exacta: ", True),
        ("Registros públicos oficiales de viajes de la New York City Taxi & Limousine Commission (TLC Trip Record Data), disponibles en ", False),
        ("https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page", True),
        (".", False),
    ])
    doc.add_rich_paragraph([
        ("Archivos integrados: ", True),
        ("Nueve archivos en formato columnar Apache Parquet correspondientes a julio, agosto y septiembre de 2026 para los tres servicios con desglose tarifario completo (Yellow Taxi, Green Taxi y High-Volume For-Hire Vehicle / HVFHV), cruzados con el catálogo oficial taxi_zone_lookup.csv (265 zonas geográficas: los 5 boroughs, los aeropuertos y la zona desconocida).", False),
    ])
    doc.add_rich_paragraph([
        ("Criterio de exclusión y privacidad: ", True),
        ("Se excluyó la categoría FHV tradicional (limusinas/bases locales) porque no reporta tarifa, propina ni pago al conductor. Los datos son públicos, anonimizados en origen (sin PII de pasajeros o conductores) y no se adjuntan los archivos crudos (~1.7 GB comprimidos) en cumplimiento de buenas prácticas de entrega.", False),
    ])

    # ---------------- SECCION 2 ----------------
    doc.add_h1("2. Ingeniería de Datos, Manipulación y Bitácora de Limpieza")
    doc.add_h2("2.1 Arquitectura de Procesamiento y Cruce Relacional")
    doc.add_paragraph(
        "Dada la escala de más de 73 millones de registros, el procesamiento tradicional en memoria con CSV resulta ineficiente. Se implementó una arquitectura analítica basada en Parquet + DuckDB, lo que permitió consultar y unificar los 9 archivos en segundos sin saturar la memoria RAM."
    )
    doc.add_bullet("Estandarización de esquemas: ", "Se homologaron nombres heterogéneos de columnas entre Yellow (tpep_pickup_datetime, total_amount), Green (lpep_pickup_datetime) y HVFHV (pickup_datetime, base_passenger_fare, driver_pay).")
    doc.add_bullet("Cálculo homogéneo de gasto total del pasajero: ", "En taxis se utilizó total_amount; en HVFHV se reconstruyó el gasto real sumando base_passenger_fare + tolls + sales_tax + congestion_surcharge + airport_fee + tips + cbd_congestion_fee + bcf (Black Car Fund).")
    doc.add_bullet("Enriquecimiento geográfico (JOIN): ", "Se integraron las claves PULocationID y DOLocationID contra el diccionario taxi_zone_lookup.csv para clasificar orígenes, destinos, boroughs y terminales aeroportuarias (JFK, LaGuardia y Newark).")

    doc.add_h2("2.2 Reglas de Calidad y Bitácora Cuantitativa")
    doc.add_paragraph(
        "Antes de calcular indicadores, se auditó el 100% de los registros crudos aplicando cinco filtros secuenciales de integridad temporal, física y financiera: (1) fecha de recogida dentro de Q3 2026, (2) cronología válida (dropoff > pickup), (3) distancia entre 0 y 100 millas, (4) duración entre 1 y 240 minutos, y (5) tarifa base y gasto total entre $0 y $1,000 USD."
    )

    bit_rows = []
    for _, r in bit.iterrows():
        bit_rows.append([
            str(r["service"]),
            f"{int(r['registros_crudos']):,}",
            f"{int(r['desc_fecha_fuera_q3']):,}",
            f"{int(r['desc_dropoff_invalido']):,}",
            f"{int(r['desc_distancia_anomala']):,}",
            f"{int(r['desc_duracion_anomala']):,}",
            f"{int(r['desc_montos_anomalos']):,}",
            f"{int(r['registros_limpios']):,}",
            f"{r['pct_retenido']:.2f}%",
        ])
    doc.add_table(
        ["Servicio", "Crudos", "Fecha != Q3", "Dropoff <= PU", "Dist. Anóm.", "Dur. Anóm.", "Monto Anóm.", "Limpios", "% Retenido"],
        bit_rows,
        col_widths=[900, 1200, 920, 1080, 1020, 980, 1020, 1240, 1000],
    )
    doc.add_paragraph(
        "Resultado de auditoría: Se depuraron 632,403 registros anómalos (principalmente distancias cero/negativas o errores de reloj en Yellow Taxi, cuya tasa de retención fue 94.46% frente a 99.95% en plataformas digitales). La base analítica final quedó validada con 72,641,491 viajes (99.14% de retención global).",
        italic=True,
        size_pt=9.5,
        color="475569",
    )

    # ---------------- SECCION 3 ----------------
    doc.add_h1("3. Análisis Exploratorio de Datos (EDA), Métricas y KPIs")
    doc.add_h2("3.1 Marco Analítico: Métricas vs KPIs vs Insights")
    doc.add_paragraph(
        "Siguiendo las mejores prácticas analíticas del módulo, se separaron las métricas descriptivas (conteos de viajes, duración, millas) de los KPIs financieros clave: Take Rate sobre tarifa base ((Fare - Driver Pay) / Fare), Ingreso Neto por Hora Ocupada, Costo por Milla ($/mi) y Tasa de Propina Comparable en pagos digitales."
    )

    res_rows = []
    for _, r in res.iterrows():
        dp_h = f"${r['pago_conductor_hora_ocupada']:.2f}/h" if pd.notna(r["pago_conductor_hora_ocupada"]) else "N/D"
        tr = f"{r['take_rate_pct_sobre_fare']:.2f}%" if pd.notna(r["take_rate_pct_sobre_fare"]) else "N/D"
        res_rows.append([
            str(r["service"]),
            f"{int(r['viajes']):,} ({r['pct_viajes']:.1f}%)",
            f"${r['ingresos_musd']:,.2f}M ({r['pct_ingresos']:.1f}%)",
            f"${r['ticket_promedio']:.2f} / ${r['ticket_mediano']:.2f}",
            f"{r['millas_promedio']:.2f} mi",
            f"{r['velocidad_mph']:.1f} mph",
            f"${r['usd_por_milla']:.2f}",
            dp_h,
            tr,
        ])
    doc.add_table(
        ["Servicio", "Viajes (%)", "Ingresos (%)", "Ticket Prom/Med", "Dist. Prom", "Vel.", "$/Milla", "Pago Cond./h", "Take Rate"],
        res_rows,
        col_widths=[780, 1380, 1420, 1280, 820, 740, 780, 1120, 1040],
    )

    doc.add_h2("3.2 Guerra del Duopolio: Uber vs Lyft (Unit Economics)")
    doc.add_paragraph(
        "Al desagregar los 62.37 millones de viajes de plataformas digitales por licencia oficial de la TLC (HV0003 = Uber; HV0005 = Lyft), emerge una diferencia estratégica en monetización: Uber domina el volumen con 72.80% de los viajes en app, pero Lyft extrae un margen porcentual y absoluto superior por cada servicio completado."
    )

    uvl_rows = []
    for _, r in uvl.iterrows():
        uvl_rows.append([
            str(r["plataforma"]),
            f"{int(r['viajes']):,} ({r['share_app_pct']:.1f}%)",
            f"${r['gasto_total_musd']:,.2f}M",
            f"${r['pago_conductor_musd']:,.2f}M",
            f"${r['margen_bruto_plataforma_musd']:,.2f}M",
            f"{r['take_rate_fare_pct']:.2f}%",
            f"${r['margen_plataforma_por_viaje']:.2f}",
            f"${r['pago_conductor_usd_hora']:.2f}/h",
            f"{r['pct_shared_match']:.2f}%",
        ])
    doc.add_table(
        ["Plataforma", "Viajes (% App)", "Gasto Total", "Pago Cond.", "Margen Bruto", "Take Rate", "Margen/Viaje", "Pago/Hora", "% Shared"],
        uvl_rows,
        col_widths=[860, 1460, 1080, 1080, 1120, 920, 980, 980, 880],
    )
    doc.add_image(
        CHARTS_DIR / "01_participacion_y_unit_economics.png",
        "Gráfica 1. Participación del mercado NYC (Q3 2026) y comparación de Unit Economics entre Uber y Lyft.",
    )

    doc.add_h2("3.3 Elasticidad por Distancia y el 'Take Rate Oculto'")
    doc.add_paragraph(
        "El costo por milla disminuye drásticamente conforme aumenta la longitud del viaje debido a la dilución de banderazos y cargos fijos. En trayectos ultracortos (<1 milla), las apps cobran $16.52/milla frente a $24.36/milla de Yellow Taxi (32% más económico para el usuario), pero simultáneamente aplican su Take Rate más alto del mercado: 36.24% sobre la tarifa base. En el rango de 5 a 10 millas ambos servicios convergen ($6.39 vs $6.48/milla), y a partir de 20+ millas el taxi tradicional vuelve a ser más barato ($4.68/mi vs $4.96/mi en apps)."
    )
    doc.add_image(
        CHARTS_DIR / "02_curva_distancia_y_take_rate.png",
        "Gráfica 2. Curva de costo por milla (punto de cruce competitivo) y Take Rate de plataformas según distancia.",
    )

    doc.add_h2("3.4 La Paradoja Horaria: Demanda Pico vs Rentabilidad por Hora")
    doc.add_paragraph(
        "Existe una relación inversa entre el volumen de viajes y la productividad financiera por hora ocupada. A las 16:00–18:00 horas la ciudad registra su mayor demanda (más de 4.1 millones de viajes acumulados por hora en el trimestre a las 18h), pero la congestión reduce la velocidad media a 12.38–13.19 mph en apps (10.29–10.71 mph en taxis) y deprime el pago al conductor a su mínimo diario ($60.87/hora a las 16h). Por el contrario, a las 04:00 AM la fluidez vial (22.74 mph) eleva el pago por hora ocupada a $77.22/h (+26.9%) y permite a las plataformas capturar un Take Rate de 25.52%."
    )
    doc.add_image(
        CHARTS_DIR / "03_dinamica_horaria_rentabilidad.png",
        "Gráfica 3. Paradoja horaria entre volumen de viajes, velocidad de circulación, pago al conductor y Take Rate.",
    )

    doc.add_h2("3.5 Geografía del Valor, Aeropuertos y Brecha de Propinas")
    doc.add_paragraph(
        "Territorialmente, Yellow Taxi está hiperconcentrado en Manhattan (87.41% de sus recogidas), mientras que las apps capturan la demanda residencial y periférica: 26.90% en Brooklyn, 22.88% en Queens y 13.39% en el Bronx (frente a solo 0.46% del taxi amarillo en el Bronx). En cuanto a concentración de ingresos, las dos principales terminales aéreas (JFK con $151.02M y LaGuardia con $126.07M) lideran el ranking de las 265 zonas de la ciudad."
    )
    doc.add_image(
        CHARTS_DIR / "04_geografia_boroughs_y_top_zonas.png",
        "Gráfica 4. Distribución de viajes por Borough de origen y Top 10 zonas generadoras de ingresos en NYC.",
    )
    doc.add_paragraph(
        "En aeropuertos, las plataformas aplican una prima sustancial frente a la tarifa regulada del taxi: en JFK Airport el ticket promedio en apps alcanza $103.46 frente a $79.07 en Yellow Taxi (+30.8% más caro). Adicionalmente, al aislar pagos con tarjeta para evitar el sesgo del efectivo no reportado en propinas, 91.33% de los pasajeros de taxi amarillo dejan propina (22.21% del fare, $4.36 promedio), mientras que en apps apenas lo hace 19.22% (4.56% del fare, $1.26 promedio). Por último, el peaje de congestión CBD aportó $36.22M en el trimestre ($30.36M vía apps y $5.84M vía Yellow Taxi)."
    )
    doc.add_image(
        CHARTS_DIR / "05_aeropuertos_y_propinas.png",
        "Gráfica 5. Brecha de tarifa promedio en aeropuertos (JFK/LaGuardia) y comparación justa de propinas (tarjeta vs app).",
    )

    doc.add_h2("3.6 Correlaciones Operativas y Financieras")
    doc.add_paragraph(
        "Sobre una muestra aleatoria reproducible de 150,000 viajes HVFHV se evaluó la matriz de correlación de Pearson [-1, +1] para anticipar colinealidades antes de futuros modelos predictivos. Se observa una alta correlación positiva entre distancia, duración, tarifa base, total cobrado y pago al conductor (r entre 0.80 y 0.99), así como una correlación inversa entre velocidad promedio y costo por milla (r = -0.27), explicada porque los trayectos cortos y congestionados absorben cargos base mínimos que disparan el precio unitario por milla. La propina como porcentaje del fare correlaciona 0.65 con la propina absoluta y solo 0.07 con el take rate, lo que sugiere que la generosidad del pasajero es un fenómeno distinto de la monetización de la plataforma."
    )
    doc.add_image(
        CHARTS_DIR / "06_matriz_correlacion_hvfhv.png",
        "Gráfica 6. Matriz de correlación de Pearson sobre variables operativas y financieras de viajes HVFHV (n = 150,000).",
    )
    doc.add_callout(
        "Lectura ejecutiva de la matriz",
        "1) Distancia, duración, tarifa, total y pago al conductor forman un bloque de alta colinealidad (r = 0.80–0.99): miden la misma escala del viaje. "
        "2) La velocidad y el USD/milla son un segundo eje, con correlación inversa (r = -0.27): los viajes cortos y congestionados tienen mayor precio unitario. "
        "3) La propina (% del fare) es casi independiente del take rate (r = 0.07): la generosidad del pasajero no explica el margen de la plataforma. "
        "Esta estructura justifica reducir dimensionalidad con PCA antes de segmentar o modelar.",
        fill="EFF6FF",
        border="1E3A8A",
    )

    doc.add_page_break()
    doc.add_h2("3.7 Reducción de Dimensionalidad: Análisis de Componentes Principales (PCA)")
    doc.add_paragraph(
        "La matriz de correlación evidenció colinealidad severa: distancia, duración, tarifa base, total cobrado y pago al conductor presentan correlaciones de 0.80 a 0.99. Para resumir esa estructura sin perder información, se aplicó PCA sobre una muestra reproducible de 150,000 viajes HVFHV y nueve variables operativas y financieras (millas, minutos, velocidad, tarifa base, pago al conductor, total, USD/milla, propina % y take rate). Las variables se estandarizaron con z-score para evitar que las magnitudes en dólares dominaran el análisis."
    )
    doc.add_paragraph(
        f"El criterio de retención fue explicar al menos 85% de la varianza acumulada. Se retuvieron {pca_meta['componentes_retenidos']} componentes que explican {pca_meta['varianza_acumulada_retenida_pct']:.1f}% de la variabilidad total. El criterio de Kaiser (autovalor > 1) habría sugerido solo {pca_meta['componentes_kaiser']} componentes (74.0%); se prefirió el umbral de 85% porque conserva la señal de propinas y velocidad, relevante para el negocio. La reducción pasa de 9 variables a 4 componentes, con una pérdida de información de solo 5.9%."
    )

    pca_rows = []
    for _, r in pca_var.head(int(pca_meta["componentes_retenidos"])).iterrows():
        pca_rows.append([
            str(r["componente"]),
            f"{r['autovalor']:.3f}",
            f"{r['var_explicada_pct']:.2f}%",
            f"{r['var_acumulada_pct']:.2f}%",
            str(r["criterio_kaiser"]),
            str(r["retenido_85pct"]),
        ])
    doc.add_table(
        ["Componente", "Autovalor", "Varianza explicada", "Varianza acumulada", "Kaiser (>1)", "Retenido (85%)"],
        pca_rows,
        col_widths=[1100, 1100, 1500, 1600, 1300, 1400],
    )

    load_labels = {
        "miles": "Millas",
        "minutes": "Minutos",
        "speed_mph": "Velocidad",
        "fare": "Tarifa base",
        "driver_pay": "Pago conductor",
        "total": "Total cobrado",
        "usd_per_mile": "USD/milla",
        "tip_pct": "Propina %",
        "take_rate": "Take rate",
    }
    pcs = [f"PC{i}" for i in range(1, int(pca_meta["componentes_retenidos"]) + 1)]
    load_rows = []
    for _, r in pca_cargas.iterrows():
        load_rows.append([load_labels.get(r["variable"], r["variable"])] + [f"{r[pc]:.2f}" for pc in pcs])
    doc.add_table(
        ["Variable"] + pcs,
        load_rows,
        col_widths=[2200, 1150, 1150, 1150, 1150],
    )
    doc.add_paragraph(
        "Interpretación de los componentes: PC1 (55.7%) es la escala o intensidad del viaje (millas, minutos, tarifa, total y pago al conductor); PC2 (18.3%) es la monetización por milla (USD/milla y take rate altos en trayectos cortos y congestionados); PC3 (10.5%) captura la cultura de propina (tip %); y PC4 (9.6%) resume velocidad/eficiencia operativa. En conjunto, cuatro componentes describen la estructura latente del negocio: qué tan largo es el viaje, cuánto se monetiza por milla, cuánto propina el pasajero y qué tan eficiente es el desplazamiento.",
        italic=True,
        size_pt=9.5,
        color="475569",
    )
    doc.add_image(
        CHARTS_DIR / "07_pca_varianza_y_cargas.png",
        "Gráfica 7. Varianza explicada, umbral de retención y cargas de las variables en los cuatro componentes principales.",
    )
    doc.add_image(
        CHARTS_DIR / "08_pca_biplot.png",
        "Gráfica 8. Biplot PC1–PC2: cada punto es un viaje; las flechas muestran la dirección e intensidad de cada variable.",
    )
    doc.add_callout(
        "Decisión metodológica",
        "PCA se usa como diagnóstico de colinealidad y compresión para segmentación/modelado. Para decisiones de pricing se conservan las variables originales porque son interpretables en dólares y minutos. Para modelos lineales o clustering se pueden usar los 4 componentes, que retienen 94.1% de la varianza y eliminan la multicolinealidad.",
        fill="F0FDF4",
        border="0F766E",
    )

    doc.add_h2("3.8 T Final: de la Base Limpia a una Tabla Lista para Modelar")
    doc.add_paragraph(
        f"La T final es la vista `t_final` construida en DuckDB a partir de la tabla depurada `trips` y el catálogo oficial de zonas. Tiene granularidad de un viaje por fila, {tfinal_res['filas_totales']} registros, {tfinal_res['columnas']} columnas y cubre del {str(tfinal_res['fecha_min'])[:10]} al {str(tfinal_res['fecha_max'])[:10]}. No contiene datos personales: la TLC publica los registros anonimizados en origen. La tabla completa se exporta a Parquet con `python scripts/00_preparar_datos.py --export-t-final` (2.2 GB) y no se versiona en Git."
    )
    doc.add_table(
        ["Grupo", "Columnas", "Ejemplos", "Uso analítico"],
        [
            ["Contexto", "2", "service, license", "Segmentar taxi vs app y Uber vs Lyft."],
            ["Tiempo", "6", "pickup, month, hour, dow", "Estacionalidad, hora pico y día de semana."],
            ["Geografía", "7", "pu, borough_pu, zone_pu, is_airport_pu", "Demanda por zona, aeropuertos y borough."],
            ["Operación", "5", "miles, minutes, speed_mph, pax", "Features de esfuerzo, congestión y viaje compartido."],
            ["Finanzas", "13", "fare, tips, total, driver_pay, take_rate", "Unit economics, propinas, pricing y margen."],
            ["Calidad", "2", "payment, target_tip_observable", "Filtrar propinas no observables en efectivo."],
            ["Target", "1", "target_tip", "Clasificación de propina (> 0)."],
        ],
        col_widths=[1350, 900, 3100, 3650],
    )
    doc.add_paragraph(
        "Contrato de modelado y prevención de fuga de información:",
        bold=True,
        size_pt=10.5,
        color="1E3A8A",
    )
    doc.add_bullet("Target de regresión (`total`): ", "se puede predecir con distancia, duración, hora, zona y servicio. No usar `fare`, `tips`, `tolls`, `tax`, `cong`, `airport`, `cbd`, `bcf`, `driver_pay`, `usd_per_mile`, `tip_pct` ni `take_rate`, porque son componentes o derivados directos del target.")
    doc.add_bullet("Target de propina (`target_tip`): ", "entrenar solo con `target_tip_observable = 1` (tarjeta en taxis y todos los viajes de apps) para no confundir propinas en efectivo no registradas con ausencia de propina. Excluir `tips`, `total` y `tip_pct` como features.")
    doc.add_bullet("Target de unit economics (`take_rate`): ", "solo está disponible en HVFHV, porque TLC publica `driver_pay` únicamente para apps. No extrapolar a Yellow/Green.")
    doc.add_callout(
        "Estado de la T final",
        f"{tfinal_res['filas_totales']} viajes | {tfinal_res['columnas']} columnas | {tfinal_res['servicios']} servicios | "
        f"{tfinal_res['pct_hvfhv']} HVFHV | {tfinal_res['pct_tip_observable']} con propina observable | "
        "Diccionario completo en el Anexo A y en `docs/diccionario_datos.md`; perfil de calidad en `outputs/tables/18_calidad_t_final.csv`.",
        fill="EFF6FF",
        border="1E3A8A",
    )

    # ---------------- SECCION 4 ----------------
    doc.add_h1("4. Visualización y Dashboard Analítico Interactivo")
    doc.add_paragraph(
        "Como complemento visual del presente reporte y herramienta principal de exposición, se construyó un dashboard analítico autocontenido en HTML mediante Bokeh (archivo dashboard/dashboard_ejecutivo_nyc.html), estructurado en seis pestañas interactivas con tarjetas KPI y tooltips dinámicos:"
    )
    doc.add_bullet("Pestaña 1 — Panorama y Cuota de Mercado: ", "Serie diaria Julio–Septiembre (evidenciando el valle estacional de finales de agosto y el repunte escolar/corporativo de septiembre) e ingresos mensuales.")
    doc.add_bullet("Pestaña 2 — Unit Economics Uber vs Lyft: ", "Comparativa directa de gasto total, pago a conductores, margen bruto, Take Rate y viajes compartidos.")
    doc.add_bullet("Pestaña 3 — Pricing, Distancia y Aeropuertos: ", "Curva interactiva $/milla, Take Rate por distancia y prima tarifaria en JFK y LaGuardia.")
    doc.add_bullet("Pestaña 4 — Dinámica Horaria y Top Zonas: ", "Doble eje horario (volumen vs pago $/hora) y ranking interactivo de las 12 zonas más rentables.")
    doc.add_bullet("Pestaña 5 — Propinas y Correlaciones: ", "Brecha de propinas por método de pago y mapa de calor interactivo de correlaciones.")
    doc.add_bullet("Pestaña 6 — PCA y T Final: ", "Varianza explicada, cargas de los componentes y ficha técnica de la tabla lista para modelar.")

    # ---------------- SECCION 5 ----------------
    doc.add_h1("5. Conclusiones, Recomendaciones y Hoja de Ruta")
    doc.add_h2("5.1 Recomendaciones Estratégicas Accionables")
    doc.add_bullet("Para plataformas digitales (Apps): ", "Atacar el segmento de trayectos largos (20+ millas y aeropuertos) con precios más competitivos frente al taxi en horas valle, e incentivar la adopción de propinas mediante sugerencias inteligentes en pantalla tras completar el viaje (actualmente 80.8% de viajes en app no dejan propina). Asimismo, los viajes compartidos (shared_match = 0.82% global) representan una palanca subexplotada en horas pico.")
    doc.add_bullet("Para flotas de Taxi Tradicional: ", "Capitalizar activamente su ventaja regulatoria y de precio en JFK (-23.6% frente a apps) y recorridos largos (>10 millas) mediante señalización clara en terminales y reservas digitales, mientras se optimiza la rotación fuera de Manhattan en franjas de madrugada.")
    doc.add_bullet("Para operadores de flota y conductores: ", "Reasignar turnos hacia ventanas de mayor eficiencia (03:00–06:00h y traslados aeroportuarios) donde la combinación de velocidad (20–23 mph) y tarifa por hora ocupada ($73–$78/h) supera ampliamente el desgaste y tráfico de la hora pico vespertina.")

    doc.add_h2("5.2 Limitaciones del Estudio")
    doc.add_bullet("Tiempo muerto entre viajes: ", "El ingreso por hora ocupada ($/h) mide únicamente el tiempo con pasajero a bordo y no descuenta espera, reposicionamiento ni costos de combustible/vehículo.")
    doc.add_bullet("Efectivo no auditado: ", "Las propinas en efectivo de taxis no quedan registradas en TLC; por ello la comparación justa se acotó exclusivamente a pagos con tarjeta.")
    doc.add_bullet("Ausencia de driver_pay en taxis: ", "TLC publica el pago neto al conductor solo para HVFHV, impidiendo calcular Take Rate equivalente en Yellow y Green Taxi.")

    doc.add_h2("5.3 Hoja de Ruta hacia Módulos 2–5 del Diplomado")
    doc.add_paragraph(
        "La T final en DuckDB (72.64M registros, 36 columnas) y los cuatro componentes principales quedan preparados para evolucionar en los siguientes módulos del diplomado hacia: (1) modelos supervisados de predicción de tarifa dinámica y probabilidad de propina (Módulos 2–3), usando `target_tip` con el filtro de observabilidad y `total` con las reglas de fuga documentadas; (2) segmentación no supervisada (clustering) de zonas origen-destino por perfil de rentabilidad y horario, donde los componentes PCA reducen la multicolinealidad; y (3) un simulador web de pricing óptimo y estimación de ingresos para flotillas."
    )

    doc.add_h2("5.4 Reproducibilidad, Estructura del Repositorio y Entrega")
    doc.add_paragraph(
        "El proyecto se entrega como repositorio reproducible. Cualquier persona puede clonarlo, instalar dependencias, descargar los datos oficiales y regenerar todas las tablas, figuras, el dashboard y este documento con un solo comando. Los datos crudos (~1.7 GB), la base DuckDB (~5.9 GB) y la T final en Parquet (~2.2 GB) no se versionan en Git: se reconstruyen desde la fuente oficial."
    )
    doc.add_table(
        ["Componente", "Ruta", "Descripción"],
        [
            ["Notebook", "notebooks/01_analisis_nyc_mobility.ipynb", "Análisis narrativo ejecutable: limpieza, EDA, correlación, PCA y T final."],
            ["Pipeline", "scripts/00_preparar_datos.py … 05_validar_resultados.py", "Descarga, base DuckDB, tablas, figuras, dashboard y Word."],
            ["Orquestador", "run_pipeline.py", "Ejecuta el pipeline completo con un comando."],
            ["Dashboard", "dashboard/dashboard_ejecutivo_nyc.html", "HTML autocontenido de 6 pestañas, sin servidor."],
            ["Reporte", "reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx", "Documento ejecutivo (versión PDF incluida)."],
            ["Diccionario", "docs/diccionario_datos.md", "Definición de las 36 columnas y reglas de fuga."],
            ["Resultados", "outputs/tables/ y outputs/charts/", "18 tablas analíticas y 8 gráficas en 300 DPI."],
        ],
        col_widths=[1300, 3700, 4900],
    )
    doc.add_paragraph("Comandos de reproducción:", bold=True, size_pt=10.5, color="1E3A8A")
    doc.add_table(
        ["Paso", "Comando"],
        [
            ["1. Clonar", "git clone https://github.com/landobr28/nyc-mobility-unit-economics.git"],
            ["2. Entrar", "cd nyc-mobility-unit-economics"],
            ["3. Entorno", "python -m venv .venv  &&  .venv\\Scripts\\activate"],
            ["4. Dependencias", "pip install -r requirements.txt"],
            ["5. Pipeline completo", "python run_pipeline.py"],
            ["6. Si los datos ya existen", "python run_pipeline.py --skip-download"],
        ],
        col_widths=[1900, 7460],
    )
    doc.add_paragraph(
        "Requisitos: Python 3.11+, DuckDB, Pandas, NumPy, scikit-learn, Matplotlib, Seaborn, Bokeh y Pillow. Tiempo estimado en un equipo de 8 núcleos: descarga 5–15 min, construcción de la base 2–5 min, análisis y reportes 2–4 min. La validación automática (`scripts/05_validar_resultados.py`) verifica que las 18 tablas, las 8 figuras y los totales clave coincidan con los publicados.",
        italic=True,
        size_pt=9.3,
        color="475569",
    )

    # ---------------- ANEXO A ----------------
    doc.add_page_break()
    doc.add_h1("Anexo A. Diccionario de Datos de la T Final")
    doc.add_paragraph(
        "Contrato de las 36 columnas de la T final (72,641,491 viajes, Q3 2026). "
        "Cada fila documenta el tipo, el grupo analítico, la descripción funcional, el rol de modelado y el riesgo de fuga. "
        "El riesgo de fuga indica si la variable puede usarse como feature: 'Alta para predecir total' significa que debe excluirse "
        "al modelar la tarifa total; para propinas, deben excluirse tips, total y tip_pct."
    )
    dic_rows = []
    for _, r in diccionario.iterrows():
        dic_rows.append([
            str(r["column_name"]),
            str(r["tipo"]),
            str(r["grupo"]),
            str(r["descripcion"]),
            str(r["rol_modelado"]),
            str(r["riesgo_fuga"]),
        ])
    doc.add_table(
        ["Columna", "Tipo", "Grupo", "Descripción", "Rol de modelado", "Riesgo de fuga"],
        dic_rows,
        col_widths=[1500, 900, 1000, 3060, 1500, 1400],
    )
    doc.add_paragraph(
        "Fuente: elaboración propia a partir de los esquemas de NYC TLC y de las transformaciones del pipeline. "
        "La versión operativa de este diccionario se genera automáticamente en outputs/tables/17_diccionario_t_final.csv y docs/diccionario_datos.md.",
        italic=True,
        size_pt=9.0,
        color="475569",
    )

    doc.save(OUT_DOCX)
    print(f"Documento Word generado exitosamente en: {OUT_DOCX}")


if __name__ == "__main__":
    build_report()
