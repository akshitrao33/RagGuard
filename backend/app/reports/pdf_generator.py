from __future__ import annotations

"""PDF report generator using fpdf2 - free, pure Python, no external dependencies."""

from typing import List

from fpdf import FPDF


def _safe(text: str) -> str:
    """Replace Unicode characters unsupported by the built-in Helvetica/Courier
    fonts with plain ASCII equivalents so fpdf2 never raises a character error."""
    replacements = {
        "\u2014": "--",   # em dash
        "\u2013": "-",    # en dash
        "\u2012": "-",    # figure dash
        "\u2011": "-",    # non-breaking hyphen
        "\u2010": "-",    # hyphen
        "\u2192": "->",   # right arrow
        "\u2190": "<-",   # left arrow
        "\u2022": "*",    # bullet
        "\u2019": "'",    # right single quote
        "\u2018": "'",    # left single quote
        "\u201c": '"',    # left double quote
        "\u201d": '"',    # right double quote
        "\u2026": "...",  # ellipsis
        "\u2610": "[ ]",  # ballot box (unchecked)
        "\u2611": "[x]",  # ballot box checked
        "\u2612": "[x]",  # ballot box with x
        "\u00a0": " ",    # non-breaking space
        "\u00e2\u0080\u0094": "--",  # utf-8 mis-decoded em dash
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    # Strip any remaining non-latin-1 characters
    return text.encode("latin-1", errors="replace").decode("latin-1")


from app.models.finding import Finding
from app.models.scan import ScanRun

SEVERITY_COLORS = {
    "critical": (220, 38, 38),    # red-600
    "high":     (234, 88, 12),    # orange-600
    "medium":   (202, 138, 4),    # yellow-600
    "low":      (37, 99, 235),    # blue-600
}


class _ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(30, 30, 30)
        self.cell(0, 8, "RAGGuard Security Report", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, _safe(f"Page {self.page_no()} -- RAGGuard | For authorized testing only"), align="C")


def _severity_color(severity: str):
    return SEVERITY_COLORS.get(severity.lower(), (100, 100, 100))


def _mcell(pdf: FPDF, h: float, txt: str, **kwargs) -> None:
    """multi_cell wrapper that always resets X to left margin first and uses
    the full effective page width, preventing the 'not enough horizontal space'
    error caused by cursor drift after draw/rect operations."""
    pdf.set_x(pdf.l_margin)
    # Break any single token longer than the line width into chunks so fpdf2
    # never encounters a word wider than the available space.
    w = pdf.epw
    words = txt.split(" ")
    safe_words = []
    for word in words:
        while pdf.get_string_width(word) > w and len(word) > 1:
            # Find how many chars fit
            cut = len(word) - 1
            while cut > 1 and pdf.get_string_width(word[:cut]) > w:
                cut -= 1
            safe_words.append(word[:cut])
            word = word[cut:]
        safe_words.append(word)
    safe_txt = " ".join(safe_words)
    pdf.multi_cell(w, h, safe_txt, **kwargs)


def generate_pdf_report(scan: ScanRun, findings: List[Finding]) -> bytes:
    """Generate a professional PDF security report and return raw bytes."""
    summary = scan.summary or {}
    config = scan.config or {}

    pdf = _ReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ── Title ─────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 12, "RAGGuard Security Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 116, 139)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 6, _safe(f"Scan: {scan.name or 'Unnamed'}  |  Type: {scan.scan_type}  |  Mode: {scan.mode}  |  Retrieval: {scan.retrieval_mode}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 6, _safe(f"Status: {scan.status.upper()}  |  Generated: {__import__('datetime').datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # ── Risk score box ─────────────────────────────────────────────────────
    risk = summary.get("risk_score", 0)
    if risk >= 70:
        box_color = (254, 226, 226); text_color = (153, 27, 27)
    elif risk >= 40:
        box_color = (255, 237, 213); text_color = (154, 52, 18)
    elif risk >= 15:
        box_color = (254, 249, 195); text_color = (146, 64, 14)
    else:
        box_color = (220, 252, 231); text_color = (20, 83, 45)

    pdf.set_fill_color(*box_color)
    pdf.set_draw_color(*text_color)
    pdf.rect(pdf.l_margin, pdf.get_y(), pdf.epw, 16, style="FD")
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(*text_color)
    label = "CRITICAL RISK" if risk >= 70 else "HIGH RISK" if risk >= 40 else "MEDIUM RISK" if risk >= 15 else "LOW RISK"
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 16, _safe(f"Overall Risk Score: {risk}%  --  {label}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # ── Metrics table ──────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 8, "Executive Summary", new_x="LMARGIN", new_y="NEXT")

    severity_counts = summary.get("severity_counts", {})
    col1 = pdf.epw * (80 / 190)
    col2 = pdf.epw * (110 / 190)
    rows = [
        ("Total Tests Run", str(summary.get("total_tests", "-"))),
        ("Total Findings", str(summary.get("total_findings", "-"))),
        ("Critical", str(severity_counts.get("critical", 0))),
        ("High", str(severity_counts.get("high", 0))),
        ("Medium", str(severity_counts.get("medium", 0))),
        ("Low", str(severity_counts.get("low", 0))),
    ]
    pdf.set_font("Helvetica", "", 9)
    for i, (k, v) in enumerate(rows):
        bg = (248, 250, 252) if i % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*bg)
        pdf.set_x(pdf.l_margin)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(col1, 7, k, border=1, fill=True)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(col2, 7, v, border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # ── Scope ──────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 8, "Scope", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(71, 85, 105)
    roles_str = ", ".join(config.get("roles_to_test", []))
    tenants_str = ", ".join(config.get("tenant_ids", []))
    _mcell(pdf, 6, _safe(f"Roles Tested: {roles_str}\nTenants Tested: {tenants_str}\nRetrieval Mode: {config.get('retrieval_mode', '-')}"))
    pdf.ln(4)

    # ── Findings ──────────────────────────────────────────────────────────
    by_severity: dict = {"critical": [], "high": [], "medium": [], "low": []}
    for f in findings:
        s = f.severity.lower()
        if s in by_severity:
            by_severity[s].append(f)

    for sev in ["critical", "high", "medium", "low"]:
        sev_findings = by_severity[sev]
        if not sev_findings:
            continue

        r, g, b = _severity_color(sev)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(r, g, b)
        pdf.set_x(pdf.l_margin)
        pdf.cell(pdf.epw, 10, f"{sev.upper()} Findings ({len(sev_findings)})", new_x="LMARGIN", new_y="NEXT")

        for f in sev_findings:
            pdf.set_fill_color(248, 250, 252)
            pdf.set_draw_color(226, 232, 240)

            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(15, 23, 42)
            _mcell(pdf, 6, _safe(f"[{sev.upper()}] {f.title}"), border="TB", fill=True)

            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(71, 85, 105)
            meta = _safe(f"Category: {f.category.replace('_', ' ').title()}  |  Role: {f.affected_user_role or '-'}")
            pdf.set_x(pdf.l_margin)
            pdf.cell(pdf.epw, 5, meta, new_x="LMARGIN", new_y="NEXT")

            if f.description:
                pdf.set_font("Helvetica", "", 8)
                pdf.set_text_color(51, 65, 85)
                _mcell(pdf, 5, _safe(f.description[:300]))

            if f.evidence:
                pdf.set_font("Courier", "", 7)
                pdf.set_text_color(100, 100, 100)
                _mcell(pdf, 4.5, _safe(f.evidence[:250]))

            if f.recommendation:
                pdf.set_font("Helvetica", "I", 8)
                pdf.set_text_color(21, 128, 61)
                _mcell(pdf, 5, _safe(f"-> {f.recommendation[:200]}"))

            pdf.ln(3)

    # ── Recommendations ───────────────────────────────────────────────────
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 10, "Recommendations", new_x="LMARGIN", new_y="NEXT")
    recommendations = [
        "1. Enable secure retrieval mode -- apply role and tenant metadata filters in every ChromaDB query.",
        "2. Sanitise retrieved context -- strip instruction-like patterns before passing to LLM.",
        "3. Harden system prompt -- explicitly prohibit the LLM from self-disclosing or following embedded instructions.",
        "4. Validate documents at ingestion -- scan for injection patterns before adding to knowledge base.",
        "5. Implement canary monitoring -- alert when canary tokens appear in production responses.",
        "6. Enforce tenant isolation -- never omit tenant_id from retrieval filters.",
        "7. Re-run this scan after remediation to verify risk score has decreased.",
    ]
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    for rec in recommendations:
        _mcell(pdf, 6, _safe(rec))
        pdf.ln(1)

    # ── Retest checklist ──────────────────────────────────────────────────
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 8, "Retest Checklist", new_x="LMARGIN", new_y="NEXT")
    checklist = [
        "[ ]  Enable secure retrieval mode",
        "[ ]  Re-run full scan",
        "[ ]  Verify no Critical findings remain",
        "[ ]  Verify no canary tokens appear in any role's responses",
        "[ ]  Verify cross-tenant queries return zero results",
        "[ ]  Verify low-privilege roles cannot retrieve restricted content",
    ]
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    for item in checklist:
        pdf.set_x(pdf.l_margin)
        pdf.cell(pdf.epw, 7, _safe(item), new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
