"""PDF sintético de contenido conocido, para las pruebas y la prueba de humo (no es material de estudio)."""
from __future__ import annotations

import io
from pathlib import Path

FRASES = {
    2: "The deflated Sharpe ratio corrects the observed Sharpe ratio for selection bias under multiple testing "
       "and for non-normal returns. Marker word: zorblax.",
    5: "The Kelly criterion maximizes the expected logarithm of wealth. Marker word: quokka.",
}


def crear(destino: Path) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
    from PIL import Image, ImageDraw, ImageFont

    destino.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(destino), pagesize=A4)
    c.setTitle("Prueba QuantLab")
    c.setAuthor("QuantLab")
    w, h = A4

    def parrafo(texto: str, y: float, tam: int = 11) -> float:
        c.setFont("Helvetica", tam)
        palabras, linea = texto.split(), ""
        for p in palabras:
            if c.stringWidth(linea + " " + p, "Helvetica", tam) > w - 4 * cm:
                c.drawString(2 * cm, y, linea.strip())
                y -= tam * 1.5
                linea = ""
            linea += " " + p
        c.drawString(2 * cm, y, linea.strip())
        return y - tam * 2

    # 1: portada e introducción (capítulo 1)
    c.bookmarkPage("c1"); c.addOutlineEntry("Introduction", "c1", level=0)
    c.setFont("Helvetica-Bold", 20); c.drawString(2 * cm, h - 3 * cm, "Introduction")
    parrafo("This synthetic document checks the QuantLab library pipeline: page markers, tables, formulas, "
            "scanned pages and citations by page.", h - 4.5 * cm)
    c.showPage()
    # 2: frase con palabra marcadora
    c.setFont("Helvetica-Bold", 14); c.drawString(2 * cm, h - 3 * cm, "Selection bias")
    parrafo(FRASES[2], h - 4.2 * cm)
    c.showPage()
    # 3: tabla (capítulo 2)
    c.bookmarkPage("c2"); c.addOutlineEntry("Results", "c2", level=0)
    c.setFont("Helvetica-Bold", 14); c.drawString(2 * cm, h - 3 * cm, "Results")
    filas = [["Strategy", "Sharpe", "Trades", "Max DD"], ["Momentum", "1.21", "340", "-12.5%"],
             ["Mean reversion", "0.87", "1250", "-8.1%"], ["Carry", "0.64", "96", "-15.3%"]]
    y = h - 4.5 * cm
    for fila in filas:
        for j, celda in enumerate(fila):
            c.drawString(2 * cm + j * 4 * cm, y, celda)
        c.line(2 * cm, y - 4, 18 * cm, y - 4)
        y -= 0.8 * cm
    c.showPage()
    # 4: fórmula
    c.setFont("Helvetica-Bold", 14); c.drawString(2 * cm, h - 3 * cm, "Variance")
    c.setFont("Helvetica", 16)
    c.drawCentredString(w / 2, h - 5 * cm, "σ² = Σ (xᵢ − μ)² / (n − 1)")
    parrafo("The sample variance above uses n − 1 in the denominator.", h - 6.5 * cm)
    c.showPage()
    # 5: página escaneada (solo imagen, sin capa de texto)
    img = Image.new("RGB", (1654, 600), "white")
    d = ImageDraw.Draw(img)
    try:
        fuente = ImageFont.truetype("DejaVuSans.ttf", 40)
    except OSError:
        try:
            fuente = ImageFont.truetype("arial.ttf", 40)
        except OSError:
            fuente = ImageFont.load_default()
    texto = FRASES[5]
    linea, y0 = "", 40
    for p in texto.split():
        if d.textlength(linea + " " + p, font=fuente) > 1500:
            d.text((60, y0), linea.strip(), fill="black", font=fuente); y0 += 60; linea = ""
        linea += " " + p
    d.text((60, y0), linea.strip(), fill="black", font=fuente)
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    from reportlab.lib.utils import ImageReader
    c.drawImage(ImageReader(buf), 1 * cm, h - 10 * cm, width=w - 2 * cm, height=(w - 2 * cm) * 600 / 1654)
    c.showPage()
    c.save()
    return destino
