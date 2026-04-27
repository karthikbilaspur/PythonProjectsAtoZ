"""
157_pdf_report_gen.py
Generate styled PDF reports from data using ReportLab
Run: python 157_pdf_report_gen.py
Output: report.pdf

pip install reportlab matplotlib
"""
import io
from datetime import datetime
from typing import List, Dict, Any
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.platypus.flowables import HRFlowable
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import matplotlib.pyplot as plt

# ==================== MOCK DATA ====================
def get_sales_data() -> Dict[str, Any]:
    return {
        "company": "Acme Corp",
        "period": "Q1 2026",
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "summary": {
            "revenue": 1_250_000,
            "cost": 820_000,
            "profit": 430_000,
            "margin": 34.4,
        },
        "sales_by_region": [
            {"region": "North America", "sales": 520_000, "growth": 12.5},
            {"region": "Europe", "sales": 410_000, "growth": 8.2},
            {"region": "Asia-Pacific", "sales": 320_000, "growth": 22.1},
        ],
        "top_products": [
            {"name": "Widget Pro", "units": 1520, "revenue": 380_000},
            {"name": "Gadget X", "units": 980, "revenue": 294_000},
            {"name": "Tool Z", "units": 2100, "revenue": 210_000},
            {"name": "Device Y", "units": 750, "revenue": 187_500},
            {"name": "Kit A", "units": 1200, "revenue": 180_000},
        ]
    }

# ==================== CHART GENERATION ====================
def create_bar_chart(data: List[Dict]) -> io.BytesIO:
    """Generate bar chart with matplotlib and return as BytesIO for ReportLab"""
    regions = [d["region"] for d in data]
    sales = [d["sales"] / 1000 for d in data] # in thousands

    plt.figure(figsize=(6, 3))
    bars = plt.bar(regions, sales, color=["#4C72B0", "#55A868", "#C44E52"])
    plt.title("Sales by Region ($K)", fontsize=12, weight="bold")
    plt.ylabel("$K")
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                 f'{height:.0f}K', ha='center', va='bottom', fontsize=9)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150)
    plt.close()
    buf.seek(0)
    return buf

# ==================== CUSTOM STYLES ====================
def get_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="Title",
        parent=styles["Heading1"],
        fontSize=24,
        textColor=colors.HexColor("#1A1A1A"),
        spaceAfter=6,
        alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        name="Subtitle",
        parent=styles["Normal"],
        fontSize=12,
        textColor=colors.HexColor("#666666"),
        spaceAfter=20,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#2C3E50"),
        spaceBefore=12,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="KPI",
        parent=styles["Normal"],
        fontSize=16,
        textColor=colors.HexColor("#2C3E50"),
        alignment=TA_CENTER,
        fontName="Helvetica-Bold"
    ))
    styles.add(ParagraphStyle(
        name="KPILabel",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#7F8C8D"),
        alignment=TA_CENTER,
        spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        name="Footer",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_CENTER,
    ))
    return styles

# ==================== PAGE TEMPLATE ====================
class NumberedCanvas(canvas.Canvas):
    """Add page numbers and header/footer to every page"""
    def __init__(self, *args, company="Acme Corp", **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
        self.company = company

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.grey)
        # Footer: Page X of Y
        self.drawRightString(
            A4[0] - 20*mm, 15*mm,
            f"Page {self._pageNumber} of {page_count}"
        )
        # Footer: Company + timestamp
        self.drawString(
            20*mm, 15*mm,
            f"{self.company} | Confidential"
        )
        # Header line
        self.setStrokeColor(colors.HexColor("#CCCCCC"))
        self.line(20*mm, A4[1] - 20*mm, A4[0] - 20*mm, A4[1] - 20*mm)

# ==================== BUILD PDF ====================
def generate_pdf(filename: str = "report.pdf"):
    data = get_sales_data()
    styles = get_styles()

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=25*mm,
        bottomMargin=25*mm,
        title=f"{data['company']} Report"
    )

    story: List[Any] = []

    # 1. Title
    story.append(Paragraph(f"{data['company']} Sales Report", styles["Title"]))
    story.append(Paragraph(f"Period: {data['period']} | Generated: {data['generated']}", styles["Subtitle"]))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 12))

    # 2. KPI Cards as table
    kpi_data = [
        [
            Paragraph(f"${data['summary']['revenue']:,}", styles["KPI"]),
            Paragraph(f"${data['summary']['cost']:,}", styles["KPI"]),
            Paragraph(f"${data['summary']['profit']:,}", styles["KPI"]),
            Paragraph(f"{data['summary']['margin']:.1f}%", styles["KPI"]),
        ],
        [
            Paragraph("Revenue", styles["KPILabel"]),
            Paragraph("Cost", styles["KPILabel"]),
            Paragraph("Profit", styles["KPILabel"]),
            Paragraph("Margin", styles["KPILabel"]),
        ]
    ]
    kpi_table = Table(kpi_data, colWidths=[40*mm]*4)
    kpi_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#ECF0F1")),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8F9FA")),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 18))

    # 3. Chart
    story.append(Paragraph("Regional Performance", styles["SectionHeader"]))
    chart_buf = create_bar_chart(data["sales_by_region"])
    story.append(Image(chart_buf, width=160*mm, height=80*mm))
    story.append(Spacer(1, 12))

    # 4. Region Table
    story.append(Paragraph("Sales by Region", styles["SectionHeader"]))
    region_table_data = [["Region", "Sales", "Growth"]]
    for r in data["sales_by_region"]:
        growth_color = colors.green if r["growth"] > 0 else colors.red
        region_table_data.append([
            r["region"],
            f"${r['sales']:,}",
            Paragraph(f'<font color="{growth_color.hexval()}">{r["growth"]:+.1f}%</font>', styles["Normal"])
        ])

    region_table = Table(region_table_data, colWidths=[60*mm, 50*mm, 50*mm])
    region_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#34495E")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
    ]))
    story.append(region_table)
    story.append(PageBreak())

    # 5. Top Products Table
    story.append(Paragraph("Top 5 Products", styles["SectionHeader"]))
    prod_data = [["Product", "Units Sold", "Revenue"]]
    for p in data["top_products"]:
        prod_data.append([p["name"], f"{p['units']:,}", f"${p['revenue']:,}"])

    prod_table = Table(prod_data, colWidths=[70*mm, 45*mm, 45*mm])
    prod_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#34495E")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
    ]))
    story.append(prod_table)

    # Build with custom canvas for page numbers
    doc.build(
        story,
        canvasmaker=lambda *args, **kw: NumberedCanvas(*args, company=data["company"], **kw)
    )
    print(f"PDF generated: {filename}")

if __name__ == "__main__":
    generate_pdf("report.pdf")