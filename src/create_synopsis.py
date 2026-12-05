import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from fpdf import FPDF


def generate_block_diagram(project_dir: str) -> str:
    results_dir = os.path.join(project_dir, "results")
    os.makedirs(results_dir, exist_ok=True)
    out_path = os.path.join(results_dir, "sentinel_block_diagram.png")

    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    def draw_box(x, y, w, h, text, fc, ec, tc="#0F172A", fs=9):
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.06,rounding_size=0.14",
            facecolor=fc, edgecolor=ec, linewidth=1.8
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=tc)

    # Blocks
    draw_box(0.3, 2.0, 1.9, 1.3, "User Input\n(URL / Email /\nSMS / HTML)\n[app.py / CLI]", "#E0F2FE", "#0284C7")
    draw_box(2.6, 2.0, 2.0, 1.3, "Preprocessing &\nScheme Stripper\n(Normalize http/https\n& Deduplicate)", "#F1F5F9", "#475569")

    draw_box(5.1, 3.4, 2.4, 1.2, "Lexical & Entropy\nExtractor (19 Signals)\n[feature_extractor.py]", "#ECFDF5", "#059669")
    draw_box(5.1, 1.9, 2.4, 1.2, "Char-CNN Branch\n512-byte ASCII +\nConv1d (3, 5, 7)", "#FEF3C7", "#D97706")
    draw_box(5.1, 0.4, 2.4, 1.2, "N-Gram MLP Branch\n4,096-dim Char 3-5\nHashingVectorizer", "#F3E8FF", "#7C3AED")

    draw_box(8.0, 1.9, 1.5, 1.3, "Fusion &\nClassifier\n(1.23M Params /\nXGBoost CUDA)", "#EDE9FE", "#6D28D9")
    draw_box(9.8, 1.9, 1.0, 1.3, "Verdict\nSAFE /\nSUSPICIOUS /\nPHISHING", "#DCFCE7", "#15803D", fs=8.2)

    arrows = [
        ((2.2, 2.65), (2.6, 2.65)),
        ((4.6, 2.65), (5.1, 4.0)),
        ((4.6, 2.65), (5.1, 2.5)),
        ((4.6, 2.65), (5.1, 1.0)),
        ((7.5, 4.0), (8.0, 2.75)),
        ((7.5, 2.5), (8.0, 2.55)),
        ((7.5, 1.0), (8.0, 2.35)),
        ((9.5, 2.55), (9.8, 2.55)),
    ]
    for p1, p2 in arrows:
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="->", lw=1.6, color="#334155"))

    ax.set_title("SENTINEL AI — System Block Diagram", fontsize=13, fontweight="bold", pad=8, color="#0F172A")
    plt.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close()
    return out_path


def _shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def build_synopsis(project_dir: str):
    block_path = generate_block_diagram(project_dir)

    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.9)
        s.right_margin = Inches(0.9)

    def center(txt, size=12, bold=False, after=4):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(txt)
        r.bold = bold
        r.font.size = Pt(size)
        return p

    def h2(txt):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(txt)
        r.bold = True
        r.font.size = Pt(11.5)
        r.font.color.rgb = RGBColor(15, 23, 42)
        return p

    def body(txt):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.18
        r = p.add_run(txt)
        r.font.size = Pt(10.5)
        return p

    center("ZEAL EDUCATION SOCIETY'S", 12, True, 2)
    center("ZEAL COLLEGE OF ENGINEERING AND RESEARCH", 14, True, 2)
    center("NARHE | PUNE - 41 | INDIA", 11, True, 2)
    center("Department of Artificial Intelligence & Machine Learning (AIML)", 11, True, 2)
    center("(Accredited with Grade 'A' by NAAC)", 10, False, 8)
    center("Record No.: ZCOER-ACAD/R/44A  |  Revision: 00  |  Date: 01/04/2021", 9.5, False, 8)
    center("PROJECT SYNOPSIS", 15, True, 6)
    center("Department: AIML   |   Academic Year: 2026-2027   |   Div: C_C1   |   Team: THE SCABBARDS", 10.5, True, 10)

    h2("1) Name of the College:")
    body("Zeal College of Engineering & Research, Narhe, Pune - 411041")

    h2("2) Name of the Course:")
    body("Bachelor of Engineering (B.E.) in Artificial Intelligence & Machine Learning (AIML)")

    h2("3) Name of the Students & Group Details:")
    t1 = doc.add_table(rows=2, cols=4)
    t1.style = "Table Grid"
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdrs1 = ["Team / Group", "Names of the Students", "Project Title", "Guide / Advisor"]
    vals1 = [
        "THE SCABBARDS\n(Div: C_C1)",
        "1. PREMKUMAR JHA (AM2317)\n2. MOHAN DUKARE (AM2311)\n3. ADITYA DHANURE (AM2309)\n4. VEDANT JADHAV (AM2316)\n5. ATHARVA GOSAVI (AM2315)",
        "SENTINEL AI: Zero-Day Phishing & Malicious URL Detection Using Deep Learning & ML Analytics",
        "Prof. Kajal Gauddab\n(Assistant Professor, Dept. of AIML)",
    ]
    for i, h in enumerate(hdrs1):
        r = t1.rows[0].cells[i].paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
        _shade(t1.rows[0].cells[i], "1E293B")
        r2 = t1.rows[1].cells[i].paragraphs[0].add_run(vals1[i])
        r2.font.size = Pt(9.5)

    h2("4) Date of Project Registration:")
    body("21/11/2026")

    h2("5) Name of the Guide:")
    body("Prof. Kajal Gauddab (Assistant Professor, Dept. of AIML)")

    h2("6) Proposed Title:")
    body("SENTINEL AI: Zero-Day Phishing & Malicious URL Detection Using Deep Learning & ML Analytics")

    h2("7) Relevance:")
    body(
        "This project lies at the intersection of Cybersecurity, Deep Learning, and Threat Intelligence. "
        "Conventional URL blacklists suffer from a critical temporal gap: they only block a malicious domain after victims are compromised. "
        "By combining scheme-normalized lexical feature engineering with GPU-accelerated neural networks, SENTINEL AI enables proactive zero-day "
        "classification across URLs, emails, SMS, and HTML login pages without external API latency."
    )

    h2("8) Introduction:")
    body(
        "Phishing attacks and credential-harvesting links drive over 80% of reported security breaches. "
        "Modern attackers routinely register valid HTTPS certificates, making protocol-only checks ineffective. "
        "SENTINEL AI addresses this by extracting 19 lexical and Shannon-entropy features alongside a dual-branch PyTorch neural network "
        "(Char-CNN + 4,096-dim Char N-Gram MLP, 1.23M parameters) trained for 100 epochs on 77,438 deduplicated multi-vector samples, "
        "complemented by an XGBoost CUDA model trained on 813,092 unique real-world URLs."
    )

    h2("9) Literature Review:")
    t2 = doc.add_table(rows=6, cols=5)
    t2.style = "Table Grid"
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdrs2 = ["Sr.", "Author / Work", "Methodology", "Dataset", "Accuracy"]
    rows2 = [
        ["1", "M. Zeeshan et al.", "Deep Learning, LSTM", "UNSW-NB15, Bot-IoT", "97.10%"],
        ["2", "O. K. Sahingoz et al.", "Random Forest, Lexical NLP", "UNB ISCX-URL2016", "97.98%"],
        ["3", "A. Al-Ahmadi et al.", "Bi-LSTM Binary Classifier", "Kaggle Phishing Bench", "98.12%"],
        ["4", "R. S. Rao & A. R. Pais", "Heuristic Rules + SVM", "UCI Repository", "96.80%"],
        ["5", "Proposed (SENTINEL AI)", "Char-CNN + N-Gram MLP (PyTorch)", "phishing-dataset (77.4k)", "95.56% (0.986 AUC)"],
    ]
    for i, h in enumerate(hdrs2):
        r = t2.rows[0].cells[i].paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(255, 255, 255)
        _shade(t2.rows[0].cells[i], "1E293B")
    for r_idx, row in enumerate(rows2):
        for c_idx, val in enumerate(row):
            r = t2.rows[r_idx + 1].cells[c_idx].paragraphs[0].add_run(val)
            r.font.size = Pt(9)

    h2("10) Objectives:")
    for obj in [
        "Construct a 19-feature lexical and Shannon-entropy extractor with scheme normalization to remove bare-domain bias.",
        "Train and benchmark GPU-accelerated XGBoost (813,092 URLs) and a 100-epoch PyTorch hybrid neural network (77,438 multi-vector samples).",
        "Validate models using deduplicated stratified splits (Accuracy, Precision, Recall, F1, ROC-AUC).",
        "Deploy a CLI inspector (src/predict.py) and an interactive dark-cyber Streamlit platform (app.py).",
    ]:
        doc.add_paragraph(obj, style="List Bullet")

    h2("11) System Block Diagram:")
    doc.add_picture(block_path, width=Inches(6.4))
    center("Figure 1: SENTINEL AI System Block Diagram", 9.5, True, 6)

    h2("12) Proposed Work:")
    for step in [
        "Dataset Ingestion & Cleaning: Deduplicate urls.json (813k) and combined_reduced.json (77.4k) and normalize http/https prefixes.",
        "Feature Extraction & Vectorization: Extract 19 lexical features + 512-char sequences + 4,096-dim character n-grams.",
        "GPU Training: Train XGBoost CUDA (3.30s, 89.44% acc, 0.9627 AUC) and PhishingNeuralNet (100 epochs, 95.56% acc, 0.9860 AUC).",
        "Deployment: Serve real-time verdicts via CLI and the SENTINEL AI Streamlit web interface.",
    ]:
        doc.add_paragraph(step, style="List Bullet")

    h2("13) Undertaking by the Guide:")
    body("The information given by us is correct and the necessary computing and software facilities are available at the institute.")
    doc.add_paragraph("\nProf. Kajal Gauddab (Guide - Dept. of AIML)          Mini Project Coordinator          Head of Department (AIML)")

    docx_out = os.path.join(project_dir, "SENTINEL_AI_Synopsis.docx")
    doc.save(docx_out)
    print(f"Synopsis DOCX saved: {docx_out}")

    # Build matching PDF via fpdf2
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_margins(18, 16, 18)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.multi_cell(0, 6.5, "ZEAL EDUCATION SOCIETY'S\nZEAL COLLEGE OF ENGINEERING AND RESEARCH, NARHE, PUNE\nDepartment of Artificial Intelligence & Machine Learning (AIML)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 7.5, "PROJECT SYNOPSIS -- SENTINEL AI (2026-2027)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    def sec(title, text):
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.multi_cell(0, 6, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9.8)
        pdf.multi_cell(0, 5.2, text, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    sec("Team THE SCABBARDS (Div: C_C1) | Guide: Prof. Kajal Gauddab",
        "1. PREMKUMAR JHA (AM2317) | 2. MOHAN DUKARE (AM2311) | 3. ADITYA DHANURE (AM2309) | 4. VEDANT JADHAV (AM2316) | 5. ATHARVA GOSAVI (AM2315)")
    sec("Proposed Title:", "SENTINEL AI: Zero-Day Phishing & Malicious URL Detection Using Deep Learning & ML Analytics")
    sec("Relevance & Introduction:",
        "Static URL blacklists fail on newly registered zero-day phishing domains, and over 80% of phishing sites use HTTPS. "
        "SENTINEL AI combines a 19-feature scheme-normalized lexical extractor with XGBoost CUDA (813,092 URLs -> 89.44% acc, 0.9627 AUC) "
        "and a 100-epoch PyTorch PhishingNeuralNet (Char-CNN + 4,096-dim N-Gram MLP, 1.23M params on 77,438 multi-vector samples -> 95.56% acc, 0.9860 AUC).")
    sec("Objectives:",
        "- De-bias URL lexical extraction via scheme normalization.\n"
        "- Train & benchmark GPU XGBoost and PyTorch PhishingNeuralNet.\n"
        "- Deliver real-time CLI (src/predict.py) and Streamlit web platform (app.py).")

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.multi_cell(0, 6, "System Block Diagram:", new_x="LMARGIN", new_y="NEXT")
    pdf.image(block_path, x=18, w=174)
    pdf.ln(3)
    sec("Undertaking:", "Prof. Kajal Gauddab (Guide, Dept. of AIML)  |  Mini Project Coordinator  |  HOD (AIML)")

    pdf_out = os.path.join(project_dir, "SENTINEL_AI_Synopsis.pdf")
    pdf.output(pdf_out)
    print(f"Synopsis PDF saved: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")


if __name__ == "__main__":
    proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_synopsis(proj)
