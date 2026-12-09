"""A4 research-note layout shared by the two human editions."""

from pathlib import Path
from xml.sax.saxutils import escape

from . import comparisons, progress
from .common import within
from .extended import appendix, details
from .report import benchmark_note, coverage, detail_value, sections, window_table


def write_pdf(doc, show_ruonia, figures, directory, *, short=False):
    from matplotlib import get_data_path
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        Image,
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    for font in ("DejaVuSerif", "DejaVuSerif-Bold", "DejaVuSans"):
        if font not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(font, str(Path(get_data_path()) / "fonts/ttf" / (font + ".ttf")))
            )
    human = doc["human"]
    edition = "Краткий отчёт" if short else "Полный отчёт"
    pdf = SimpleDocTemplate(
        str(directory / ("SUMMARY.pdf" if short else "REPORT.pdf")),
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=47,
        bottomMargin=42,
        title=edition + " · " + human["entity_name"],
    )
    width = pdf.width - 12

    def para(value, size=10, font="DejaVuSerif", gap=6, color="#20312e", heading=False):
        return Paragraph(
            escape(str(value).replace("**", "")),
            ParagraphStyle(
                "article",
                fontName=font,
                fontSize=size,
                leading=size * 1.38,
                spaceAfter=gap,
                textColor=colors.HexColor(color),
                keepWithNext=heading,
            ),
        )

    def heading(value):
        return para(value, 14, "DejaVuSerif-Bold", gap=7, heading=True)

    def table(labels, rows, fractions=None):
        cells = [
            [para(detail_value(v), 8, "DejaVuSans", 0) for v in row]
            for row in [labels, *rows]
        ]
        widths = (
            [width * x for x in fractions]
            if fractions
            else [width / len(labels)] * len(labels)
        )
        t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("LINEABOVE", (0, 0), (-1, 0), 1, colors.HexColor("#38655a")),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.65, colors.HexColor("#38655a")),
                    ("LINEBELOW", (0, -1), (-1, -1), 0.45, colors.lightgrey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        return t

    story = [
        para(f"{edition}   /   {doc['run_id']}", 9, "DejaVuSans", 9),
        para(human["entity_name"], 23, "DejaVuSerif-Bold", 10),
        para("Аннотация. " + human["finding"], 11, gap=14),
        heading("Данные и метод"),
        para(human["protocol"]),
        para(human["search_summary"]),
        heading("Итоговый результат"),
    ]
    _, matrix = window_table(doc, show_ruonia)
    # Single-line cells let all metrics for a sample share a common baseline.
    compact_labels = {
        "Глубина MDD, %": "MDD NAV, %",
        "Оборот/год, ×": "Об./год, ×",
        "P&L/оборот, б.п.": "P&L/об., б.п.",
        "Net/оборот в долях NAV, б.п.": "Net/об. NAV, б.п.",
    }
    matrix[0] = [compact_labels.get(label, label) for label in matrix[0]]
    for row in matrix[1:]:
        row[1] = str(row[1]).replace(" — ", "–").replace(" кварталов", " кв.")
    matrix = [[" ".join(str(v).split()) for v in row] for row in matrix]
    font, size, padding = "DejaVuSans", 8.0, 2.0
    natural = [
        max(pdfmetrics.stringWidth(v, font, size) for v in column) + 2 * padding
        for column in zip(*matrix)
    ]
    scale = min(1.0, width / sum(natural))
    result = Table(
        matrix, colWidths=[w * scale for w in natural], repeatRows=1, hAlign="LEFT"
    )
    result.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), font, size * scale, size * scale * 1.35),
                ("LEFTPADDING", (0, 0), (-1, -1), padding * scale),
                ("RIGHTPADDING", (0, 0), (-1, -1), padding * scale),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("LINEABOVE", (0, 0), (-1, 0), 1, colors.HexColor("#38655a")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.65, colors.HexColor("#38655a")),
                ("LINEBELOW", (0, -1), (-1, -1), 0.45, colors.lightgrey),
            ]
        )
    )
    story.extend(
        [
            result,
            Spacer(1, 6),
            para(benchmark_note(doc), 9),
            para(human["basis_note"], 9),
            para(human["transfer_note"]),
            para(human["execution_note"]),
        ]
    )
    main, extra = sections(figures)
    number = 0

    def plates(items, title=None):
        nonlocal number
        for i, item in enumerate(items):
            number += 1
            img = Image(str(within(directory, item["path"])))
            scale = min(width / img.imageWidth, 395 / img.imageHeight)
            img.drawWidth, img.drawHeight = (
                img.imageWidth * scale,
                img.imageHeight * scale,
            )
            story.append(
                KeepTogether(
                    [
                        *([heading(title)] if title and i == 0 else []),
                        img,
                        para(f"Рис. {number}. {item['caption']}", 8.5, gap=10),
                    ]
                )
            )

    def tables(groups):
        for title, labels, rows in groups:
            story.append(heading(title))
            for start in range(1, max(2, len(labels)), 4):
                indices = [0, *range(start, min(start + 4, len(labels)))]
                widths = (
                    [0.35] + [0.65 / (len(indices) - 1)] * (len(indices) - 1)
                    if len(indices) > 1
                    else None
                )
                # Bounded tables avoid repeatedly measuring thousands of remaining rows on every page.
                for offset in range(0, len(rows), 40):
                    story.extend(
                        [
                            table(
                                [labels[i] for i in indices],
                                [
                                    [r[i] for i in indices]
                                    for r in rows[offset : offset + 40]
                                ],
                                widths,
                            ),
                            Spacer(1, 6),
                        ]
                    )

    from .report import requested_tables
    tables(requested_tables(doc))
    tables(progress.table(doc))
    if main:
        plates(main, "Доходность и ход эволюции")
    note = coverage(doc, figures, short)
    story.append(para("Источник · " + doc["run_id"], 8, "DejaVuSans"))
    groups = [*comparisons.tables(doc, short), *appendix(doc, short)]
    if groups or extra:
        if not short:
            story.append(PageBreak())
        story.append(heading("Приложение. Диагностика поиска"))
        plates(extra)
        tables(groups)

    if not short:
        tables(details(doc))

    if note:
        story.append(
            para("Примечание о доступности графиков. " + note, 8.5, color="#586961")
        )

    def footer(canvas, template):
        canvas.setFillColor(colors.HexColor("#486058"))
        canvas.setFont("DejaVuSans", 8)
        canvas.drawString(42, 23, f"{edition}   /   {doc['run_id']}"[:90])
        canvas.drawRightString(A4[0] - 42, 23, str(template.page))

    pdf.build(story, onFirstPage=footer, onLaterPages=footer)
