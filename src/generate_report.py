import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from fpdf import FPDF
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def parse_training_log(log_path: str):
    epochs, losses, accs, f1s, aucs = [], [], [], [], []
    pat = re.compile(
        r"Epoch\s+(\d+)/\d+\s+\|\s+TrainLoss:\s+([\d.]+)\s+\|\s+ValAcc:\s+([\d.]+)%\s+\|\s+ValF1:\s+([\d.]+)\s+\|\s+ValAUC:\s+([\d.]+)"
    )
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            m = pat.search(line)
            if m:
                epochs.append(int(m.group(1)))
                losses.append(float(m.group(2)))
                accs.append(float(m.group(3)))
                f1s.append(float(m.group(4)))
                aucs.append(float(m.group(5)))
    return epochs, losses, accs, f1s, aucs


def generate_figures(project_dir: str):
    results_dir = os.path.join(project_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    # 1. Training curves from results/training_nn.log
    log_path = os.path.join(results_dir, "training_nn.log")
    epochs, losses, accs, f1s, aucs = parse_training_log(log_path)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    ax1.plot(epochs, losses, color="#2563EB", linewidth=2, label="Train Loss (BCE)")
    ax1.set_title("100-Epoch Training Loss Convergence", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("BCEWithLogitsLoss")
    ax1.grid(alpha=0.3)
    ax1.legend()

    ax2.plot(epochs, accs, color="#16A34A", linewidth=2, label="Val Accuracy (%)")
    ax2.plot(epochs, [a * 100 for a in aucs], color="#9333EA", linewidth=2, linestyle="--", label="Val ROC-AUC (x100)")
    ax2.axvline(62, color="#DC2626", linestyle=":", linewidth=1.3, label="Best Checkpoint (Epoch 62)")
    ax2.set_title("Validation Accuracy & ROC-AUC (15,488 Samples)", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Score (%)")
    ax2.set_ylim(92, 100)
    ax2.grid(alpha=0.3)
    ax2.legend(loc="lower right", fontsize=8.5)

    plt.tight_layout()
    curves_path = os.path.join(results_dir, "nn_training_curves.png")
    plt.savefig(curves_path, dpi=200)
    plt.close()

    # 2. Confusion Matrix & Model Comparison
    cm = np.array([[8684, 303], [385, 6116]])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    im = ax1.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax1.set_title("PhishingNeuralNet Confusion Matrix (Val Set)", fontsize=11, fontweight="bold")
    plt.colorbar(im, ax=ax1, fraction=0.046)
    ax1.set_xticks([0, 1])
    ax1.set_yticks([0, 1])
    ax1.set_xticklabels(["Benign (0)", "Phishing (1)"])
    ax1.set_yticklabels(["Benign (0)", "Phishing (1)"])
    thresh = cm.max() / 2.0
    for i in range(2):
        for j in range(2):
            ax1.text(j, i, f"{cm[i, j]:,}", ha="center", va="center",
                     color="white" if cm[i, j] > thresh else "black", fontsize=12, fontweight="bold")
    ax1.set_ylabel("True Label")
    ax1.set_xlabel("Predicted Label")

    models = ["LogReg\n(URLs)", "XGBoost GPU\n(URLs)", "PhishingNeuralNet\n(Multi-Vector)"]
    acc_vals = [78.57, 89.44, 95.56]
    auc_vals = [87.12, 96.27, 98.60]
    x = np.arange(len(models))
    w = 0.34
    ax2.bar(x - w / 2, acc_vals, width=w, color="#16A34A", label="Accuracy (%)")
    ax2.bar(x + w / 2, auc_vals, width=w, color="#0F766E", label="ROC-AUC (x100)")
    for xi, a, u in zip(x, acc_vals, auc_vals):
        ax2.text(xi - w / 2, a + 0.8, f"{a:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
        ax2.text(xi + w / 2, u + 0.8, f"{u:.1f}", ha="center", fontsize=8.5, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, fontsize=9)
    ax2.set_ylim(70, 104)
    ax2.set_title("Model Performance Comparison", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", alpha=0.3)
    ax2.legend(fontsize=8.5)

    plt.tight_layout()
    cm_path = os.path.join(results_dir, "nn_confusion_matrix.png")
    plt.savefig(cm_path, dpi=200)
    plt.close()

    # 3. System Architecture Diagram
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    boxes = [
        (0.3, 1.5, 2.0, 1.3, "1. Client Input\n(SENTINEL AI UI / CLI)\nURL, Email, SMS, HTML", "#E0F2FE", "#0284C7"),
        (2.8, 2.3, 2.2, 1.2, "2a. Lexical Extractor\n19 Features + Entropy\n(feature_extractor.py)", "#ECFDF5", "#059669"),
        (2.8, 0.7, 2.2, 1.2, "2b. Text Vectorizer\n512-char ASCII +\n4,096 Char N-Grams", "#FEF3C7", "#D97706"),
        (5.5, 1.5, 2.3, 1.3, "3. PhishingNeuralNet\nChar-CNN (3,5,7) + MLP\n1.23M Params (CUDA)", "#F3E8FF", "#7C3AED"),
        (8.3, 1.5, 1.9, 1.3, "4. Risk Verdict\nSAFE / SUSPICIOUS /\nPHISHING + Signals", "#DCFCE7", "#15803D"),
    ]
    for x0, y0, bw, bh, label, fc, ec in boxes:
        rect = mpatches.FancyBboxPatch((x0, y0), bw, bh, boxstyle="round,pad=0.08,rounding_size=0.15",
                                       facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(rect)
        ax.text(x0 + bw / 2, y0 + bh / 2, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#111827")

    arrows = [
        ((2.3, 2.15), (2.8, 2.9)),
        ((2.3, 2.15), (2.8, 1.3)),
        ((5.0, 2.9), (5.5, 2.3)),
        ((5.0, 1.3), (5.5, 2.0)),
        ((7.8, 2.15), (8.3, 2.15)),
    ]
    for p1, p2 in arrows:
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="->", lw=1.8, color="#374151"))

    ax.set_title("SENTINEL AI — End-to-End Neural Phishing Detection Architecture", fontsize=12, fontweight="bold", pad=6)
    arch_path = os.path.join(results_dir, "sentinel_architecture.png")
    plt.savefig(arch_path, dpi=200, bbox_inches="tight")
    plt.close()

    return curves_path, cm_path, arch_path


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_shading(hdr_cells[i], "1E293B")

    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            cells[c_idx].text = ""
            p = cells[c_idx].paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9.5)
            set_cell_shading(cells[c_idx], bg)

    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)

    doc.add_paragraph()


def add_heading(doc: Document, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = "Calibri"
        run.font.color.rgb = RGBColor(15, 23, 42) if level == 1 else RGBColor(30, 41, 59)
    return h


def add_body(doc: Document, text: str, bold_prefix: str = None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        r0.bold = True
        r0.font.size = Pt(11)
    r = p.add_run(text)
    r.font.size = Pt(11)
    return p


def add_bullet(doc: Document, text: str, bold_prefix: str = None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        r0.bold = True
        r0.font.size = Pt(10.5)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    return p


def build_report(project_dir: str):
    curves_path, cm_path, arch_path = generate_figures(project_dir)

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    style_normal = doc.styles["Normal"]
    style_normal.font.name = "Calibri"
    style_normal.font.size = Pt(11)

    # --- TITLE PAGE ---
    def add_centered(txt, size=12, bold=False, color=RGBColor(15, 23, 42), space_after=6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(txt)
        r.bold = bold
        r.font.size = Pt(size)
        r.font.color.rgb = color
        return p

    add_centered("A PROJECT BASED LEARNING (PBL) REPORT ON", size=12, bold=True, space_after=14)
    add_centered(
        "SENTINEL AI – ZERO-DAY PHISHING & MALICIOUS URL DETECTION USING DEEP LEARNING & ML ANALYTICS",
        size=18, bold=True, color=RGBColor(15, 23, 42), space_after=18
    )
    add_centered(
        "SUBMITTED TO THE SAVITRIBAI PHULE PUNE UNIVERSITY, PUNE\nIN PARTIAL FULFILLMENT OF THE REQUIREMENTS FOR THE DEGREE OF",
        size=11, space_after=8
    )
    add_centered("BACHELOR OF ENGINEERING (Artificial Intelligence & Machine Learning)", size=12, bold=True, space_after=18)
    add_centered("SUBMITTED BY", size=11, bold=True, space_after=8)
    add_centered(
        "TEAM THE SCABBARDS (DIV: C_C1)\n"
        "1. PREMKUMAR JHA (Roll No: AM2317)\n"
        "2. MOHAN DUKARE (Roll No: AM2311)\n"
        "3. ADITYA DHANURE (Roll No: AM2309)\n"
        "4. VEDANT JADHAV (Roll No: AM2316)\n"
        "5. ATHARVA GOSAVI (Roll No: AM2315)",
        size=11.5, bold=True, space_after=16
    )
    add_centered("UNDER THE GUIDANCE OF\nProf. Kajal Gauddab\n(Assistant Professor, Dept. of AIML)", size=11, bold=True, space_after=20)
    add_centered(
        "DEPARTMENT OF ARTIFICIAL INTELLIGENCE & MACHINE LEARNING (AIML)\n"
        "ZEAL COLLEGE OF ENGINEERING & RESEARCH, NARHE, PUNE - 411041\n"
        "SAVITRIBAI PHULE PUNE UNIVERSITY\n"
        "2026 - 2027",
        size=11.5, bold=True, space_after=10
    )
    doc.add_page_break()

    # --- CERTIFICATE ---
    add_centered("CERTIFICATE", size=15, bold=True, space_after=18)
    add_body(
        doc,
        "This is to certify that the Project Based Learning (PBL) report entitled "
        "\"SENTINEL AI – ZERO-DAY PHISHING & MALICIOUS URL DETECTION USING DEEP LEARNING & ML ANALYTICS\" "
        "submitted by PREMKUMAR JHA (AM2317), MOHAN DUKARE (AM2311), ADITYA DHANURE (AM2309), VEDANT JADHAV (AM2316), and ATHARVA GOSAVI (AM2315) "
        "of Team THE SCABBARDS (Div: C_C1) is a bonafide record of work carried out under the supervision and guidance of "
        "Prof. Kajal Gauddab in the Department of Artificial Intelligence & Machine Learning, Zeal College of Engineering & Research, "
        "Narhe, Pune, affiliated to Savitribai Phule Pune University, during the academic year 2026–2027."
    )
    doc.add_paragraph("\n\n")
    add_styled_table(
        doc,
        ["Project Guide", "Mini Project Coordinator", "Head of Department (AIML)"],
        [["Prof. Kajal Gauddab\nDept. of AIML, ZCOER", "Mini Project Coordinator\nDept. of AIML, ZCOER", "Head of Department\nDept. of AIML, ZCOER"]],
    )
    doc.add_page_break()

    # --- ACKNOWLEDGEMENT ---
    add_centered("ACKNOWLEDGEMENT", size=15, bold=True, space_after=14)
    add_body(
        doc,
        "It gives us immense pleasure and satisfaction to present this Project Based Learning report on "
        "\"SENTINEL AI – Zero-Day Phishing & Malicious URL Detection Using Deep Learning & ML Analytics\". "
        "We express our sincere gratitude to our project guide Prof. Kajal Gauddab (Assistant Professor, Department of AIML) "
        "for her invaluable guidance, technical insights, and continuous encouragement throughout this project."
    )
    add_body(
        doc,
        "We are grateful to the Head of the Department of Artificial Intelligence & Machine Learning and the Principal of "
        "Zeal College of Engineering & Research, Narhe, Pune for providing the laboratory and GPU computing facilities required "
        "to train and evaluate our deep learning and gradient-boosted models. Finally, we thank our peers and family members "
        "for their constant support."
    )
    add_body(doc, "PREMKUMAR JHA (AM2317), MOHAN DUKARE (AM2311), ADITYA DHANURE (AM2309), VEDANT JADHAV (AM2316), ATHARVA GOSAVI (AM2315) — Dept. of AIML", bold_prefix="Submitted By: ")
    doc.add_page_break()

    # --- ABSTRACT ---
    add_centered("ABSTRACT", size=15, bold=True, space_after=14)
    add_body(
        doc,
        "Phishing attacks, smishing SMS lures, deceptive emails, and credential-harvesting web pages account for a majority of modern cybersecurity breaches. "
        "Traditional static URL blacklists suffer from a critical temporal gap: newly registered zero-day phishing domains remain unblocked until after victims are compromised. "
        "Furthermore, modern phishing sites routinely adopt HTTPS certificates, rendering protocol-only indicators unreliable.",
        bold_prefix="Context & Problem: "
    )
    add_body(
        doc,
        "To address this challenge, this project designs and implements SENTINEL AI, an end-to-end phishing and malicious content detection platform. "
        "The system combines a 19-feature lexical and Shannon-entropy extractor (src/feature_extractor.py) with two GPU-accelerated models: "
        "(1) an XGBoost CUDA classifier trained on 813,092 deduplicated real-world URLs, and (2) a PyTorch hybrid neural network (PhishingNeuralNet) "
        "combining multi-scale 1D Character Convolutions (kernels 3, 5, 7) with a 4,096-dimensional character n-gram MLP (1,231,233 trainable parameters) "
        "trained for 100 epochs on 77,438 deduplicated multi-vector samples (URLs, emails, SMS, and HTML). A dark olive-black Streamlit web interface (app.py) "
        "provides real-time threat scanning, animated stage telemetry, and backend-verified security checks.",
        bold_prefix="Proposed Solution: "
    )
    add_body(
        doc,
        "On 162,619 unseen URLs, XGBoost GPU achieved 89.44% accuracy and 0.9627 ROC-AUC in 3.30 seconds. "
        "On 15,488 unseen multi-vector validation samples, the 100-epoch PhishingNeuralNet achieved 95.56% accuracy, 95.28% precision, "
        "94.08% recall, 0.9467 F1-Score, and 0.9860 ROC-AUC, demonstrating strong zero-day generalization across URLs, SMS, emails, and HTML.",
        bold_prefix="Results & Conclusion: "
    )
    doc.add_page_break()

    # --- ABBREVIATIONS, FIGURES, TABLES ---
    add_heading(doc, "LIST OF ABBREVIATIONS", level=1)
    add_styled_table(
        doc,
        ["Abbreviation", "Full Form"],
        [
            ["AI / ML", "Artificial Intelligence / Machine Learning"],
            ["CNN", "Convolutional Neural Network"],
            ["CUDA", "Compute Unified Device Architecture (NVIDIA GPU)"],
            ["DGA", "Domain Generation Algorithm"],
            ["MLP", "Multi-Layer Perceptron"],
            ["ROC-AUC", "Receiver Operating Characteristic – Area Under Curve"],
            ["URL", "Uniform Resource Locator"],
        ],
        col_widths=[1.8, 4.7]
    )

    add_heading(doc, "LIST OF FIGURES & TABLES", level=1)
    add_bullet(doc, "Figure 4.1: SENTINEL AI End-to-End Neural Phishing Detection Architecture")
    add_bullet(doc, "Figure 7.1: 100-Epoch Training Loss, Validation Accuracy & ROC-AUC Curves")
    add_bullet(doc, "Figure 7.2: PhishingNeuralNet Confusion Matrix & Cross-Model Comparison")
    add_bullet(doc, "Table 1.1 & 1.2: Hardware and Software Requirements Specification")
    add_bullet(doc, "Table 2.1: Literature Survey Comparative Summary Matrix")
    add_bullet(doc, "Table 5.1: Project Source Code Modular Decomposition")
    add_bullet(doc, "Table 6.1: Functional & Inference Verification Test Cases")
    add_bullet(doc, "Table 7.1: Comparative Performance of Baseline, XGBoost GPU, and PhishingNeuralNet")
    doc.add_page_break()

    # --- CHAPTER 1 ---
    add_heading(doc, "CHAPTER 1: INTRODUCTION", level=1)
    add_heading(doc, "1.1 Project Overview", level=2)
    add_body(
        doc,
        "SENTINEL AI is a full-stack AI-powered phishing and malicious URL detection platform built in Python, PyTorch, XGBoost, and Streamlit. "
        "It inspects raw URLs, email text, SMS messages, and HTML login snippets in real time without relying on external blacklists or live page execution."
    )
    add_heading(doc, "1.2 Motivation & Problem Definition", level=2)
    add_body(
        doc,
        "Static blocklists fail against newly created zero-day phishing domains, and over 80% of modern phishing sites use valid HTTPS certificates. "
        "Our objective is to build a fast, de-biased machine learning and deep learning pipeline that detects obfuscation, typosquatting, "
        "suspicious keywords, and structural anomalies directly from input text."
    )
    add_heading(doc, "1.3 Objectives", level=2)
    add_bullet(doc, "Engineer a 19-feature lexical and Shannon-entropy extractor with scheme normalization to eliminate bare-domain bias.")
    add_bullet(doc, "Train and benchmark GPU-accelerated XGBoost (813k+ URLs) and a 100-epoch PyTorch hybrid neural network (77k+ multi-vector samples).")
    add_bullet(doc, "Deliver a CLI inspector (src/predict.py) and a production-grade Streamlit web application (app.py) backed strictly by real model outputs.")

    add_heading(doc, "1.4 Hardware & Software Requirements", level=2)
    add_styled_table(
        doc,
        ["Component", "Specification Used & Verified"],
        [
            ["Processor (CPU)", "13th Gen Intel Core i5-13420H"],
            ["Graphics (GPU)", "NVIDIA GeForce RTX 3050 A Laptop GPU (4,094 MiB VRAM, Driver 610.91)"],
            ["System Memory (RAM)", "15.64 GB DDR4/DDR5"],
        ],
        col_widths=[2.2, 4.3]
    )
    add_styled_table(
        doc,
        ["Software / Library", "Version & Role"],
        [
            ["Python", "3.13 (Virtual Environment .venv)"],
            ["PyTorch (CUDA)", "2.14.1+cu126 — PhishingNeuralNet training & GPU inference"],
            ["XGBoost / scikit-learn", "3.4.1 / 1.9.1 — CUDA Hist Gradient Boosting, Logistic Regression, Metrics"],
            ["Streamlit / Matplotlib", "1.68.0 / 3.11.2 — Web UI & evaluation visualizations"],
        ],
        col_widths=[2.2, 4.3]
    )

    # --- CHAPTER 2 ---
    add_heading(doc, "CHAPTER 2: LITERATURE SURVEY", level=1)
    add_body(
        doc,
        "Prior phishing detection research spans static blacklists, lexical Random Forest/SVM classifiers, and sequence-based deep learning models. "
        "Table 2.1 summarizes representative works alongside our proposed SENTINEL AI system."
    )
    add_styled_table(
        doc,
        ["Sr.", "Author / Work", "Methodology", "Dataset", "Reported Accuracy"],
        [
            ["1", "M. Zeeshan et al.", "Deep Learning, LSTM", "UNSW-NB15, Bot-IoT", "97.10%"],
            ["2", "O. K. Sahingoz et al.", "Random Forest, Lexical NLP", "UNB ISCX-URL2016", "97.98%"],
            ["3", "A. Al-Ahmadi et al.", "Bi-LSTM Binary Classifier", "Kaggle Phishing Bench", "98.12%"],
            ["4", "R. S. Rao & A. R. Pais", "Heuristic Rules + SVM", "UCI Repository", "96.80%"],
            ["5", "Proposed (SENTINEL AI)", "Char-CNN + N-Gram MLP (PyTorch)", "ealvaradob/phishing-dataset (77.4k)", "95.56% (0.9860 AUC)"],
        ],
        col_widths=[0.5, 1.5, 1.8, 1.5, 1.2]
    )

    # --- CHAPTER 3 & 4 ---
    add_heading(doc, "CHAPTER 3: SYSTEM MODELING & REQUIREMENTS", level=1)
    add_body(
        doc,
        "Data exploration of data/phishing-dataset/urls.json (835,697 rows) revealed a critical scheme bias: 88.3% of benign URLs lacked an explicit http/https prefix "
        "compared to 55.0% of phishing URLs. To prevent the model from falsely penalizing https:// URLs, src/feature_extractor.py normalizes away the explicit scheme "
        "before computing length and delimiter features, and duplicates are removed prior to stratified 80/20 splitting."
    )

    add_heading(doc, "CHAPTER 4: SYSTEM DESIGN & ARCHITECTURE", level=1)
    add_body(
        doc,
        "SENTINEL AI employs a dual-branch deep learning architecture fused with deterministic lexical inspection. "
        "Input text is encoded simultaneously into a 512-byte ASCII sequence for 1D convolutions (kernel sizes 3, 5, 7) and a 4,096-dimensional L2-normalized "
        "character 3–5 gram vector for dense feature extraction."
    )
    block_path = os.path.join(project_dir, "results", "sentinel_block_diagram.png")
    if os.path.exists(block_path):
        doc.add_picture(block_path, width=Inches(6.2))
        add_centered("Figure 4.1: SENTINEL AI System Block Diagram", size=9.5, bold=True, space_after=8)
    doc.add_picture(arch_path, width=Inches(6.2))
    add_centered("Figure 4.2: SENTINEL AI End-to-End Neural Phishing Detection Architecture", size=9.5, bold=True, space_after=10)

    # --- CHAPTER 5 ---
    add_heading(doc, "CHAPTER 5: CODING IMPLEMENTATION", level=1)
    add_styled_table(
        doc,
        ["Module", "Responsibility"],
        [
            ["src/feature_extractor.py", "Extracts 19 scheme-normalized lexical, structural, keyword, and Shannon entropy features."],
            ["src/train.py", "Trains Logistic Regression baseline and 100-round GPU XGBoost on 813,092 unique URLs."],
            ["src/train_nn.py", "Trains 1.23M-parameter PyTorch PhishingNeuralNet for 100 epochs on CUDA with live ETA logging."],
            ["src/predict.py", "Unified CLI & Python API loader supporting phishing_detector_nn.pt and .joblib models."],
            ["app.py", "Dark olive-black (#0B0D09 / #171D12 / #C5F56A) Streamlit web interface with 5-stage animated scanner."],
        ],
        col_widths=[2.0, 4.5]
    )

    # --- CHAPTER 6 ---
    add_heading(doc, "CHAPTER 6: TESTING & VALIDATION", level=1)
    add_styled_table(
        doc,
        ["Test Case", "Input Sample", "Expected", "Observed Output"],
        [
            ["TC-01 (Safe URL)", "https://github.com/torvalds/linux", "BENIGN", "BENIGN (100.0% conf, 0.0% risk)"],
            ["TC-02 (Search URL)", "https://www.google.com/search?q=machine+learning+cybersecurity", "BENIGN", "BENIGN (100.0% conf, 0.0% risk)"],
            ["TC-03 (Brand Spoof)", "http://paypal.account-verify-security-center.com/update/login.php?token=93821a", "PHISHING", "PHISHING (100.0% conf)"],
            ["TC-04 (IP Trap)", "http://192.168.1.105:8080/secure-login/appleid/verify.php", "PHISHING", "PHISHING (100.0% conf)"],
            ["TC-05 (Docs URL)", "https://scikit-learn.org/stable/modules/ensemble.html", "BENIGN", "BENIGN (99.87% conf, 0.13% risk)"],
        ],
        col_widths=[1.2, 2.5, 0.9, 1.9]
    )

    # --- CHAPTER 7 ---
    add_heading(doc, "CHAPTER 7: RESULTS & PERFORMANCE ANALYSIS", level=1)
    add_styled_table(
        doc,
        ["Model", "Dataset", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"],
        [
            ["Logistic Regression", "urls.json (813k)", "78.57%", "—", "—", "0.7742", "0.8712"],
            ["XGBoost GPU (100 rounds)", "urls.json (813k)", "89.44%", "91.46%", "85.31%", "0.8828", "0.9627"],
            ["PhishingNeuralNet (100 ep)", "combined_reduced (77.4k)", "95.56%", "95.28%", "94.08%", "0.9467", "0.9860"],
        ],
        col_widths=[1.7, 1.4, 0.7, 0.7, 0.7, 0.7, 0.7]
    )
    doc.add_picture(curves_path, width=Inches(6.2))
    add_centered("Figure 7.1: 100-Epoch Training Loss, Validation Accuracy & ROC-AUC Curves", size=9.5, bold=True, space_after=8)
    doc.add_picture(cm_path, width=Inches(6.2))
    add_centered("Figure 7.2: PhishingNeuralNet Confusion Matrix (Best Epoch 62) & Model Comparison", size=9.5, bold=True, space_after=10)

    # --- CHAPTER 8 ---
    add_heading(doc, "CHAPTER 8: CONCLUSION AND FUTURE WORK", level=1)
    add_body(
        doc,
        "SENTINEL AI successfully bridges the gap between lightweight lexical analysis and deep character-level representation learning. "
        "By training a 1.23M-parameter PyTorch neural network across URLs, emails, SMS, and HTML, the platform achieves 95.56% validation accuracy "
        "and 0.9860 ROC-AUC while serving real-time predictions through a polished cybersecurity web interface."
    )
    add_heading(doc, "8.1 Limitations & Future Work", level=2)
    add_bullet(doc, "Current checks are purely lexical and content-based; live WHOIS domain age, DNS/ASN reputation, and TLS certificate chain checks are not queried.")
    add_bullet(doc, "Future work includes integrating a FastAPI REST microservice, browser extension support, and optional WHOIS/DNS enrichment.")

    # --- REFERENCES & APPENDICES ---
    add_heading(doc, "REFERENCES", level=1)
    refs = [
        "[1] E. Alvarado, 'Phishing Datasets (ealvaradob/phishing-dataset),' Hugging Face, 2024.",
        "[2] A. Paszke et al., 'PyTorch: An Imperative Style, High-Performance Deep Learning Library,' NeurIPS, 2019.",
        "[3] T. Chen and C. Guestrin, 'XGBoost: A Scalable Tree Boosting System,' ACM SIGKDD, 2016.",
        "[4] O. K. Sahingoz et al., 'Machine learning based phishing detection from URLs,' Expert Systems with Applications, 2019.",
        "[5] Savitribai Phule Pune University, 'B.E. AIML Project Based Learning Guidelines,' 2026.",
    ]
    for rf in refs:
        add_body(doc, rf)

    add_heading(doc, "APPENDIX A: DELIVERED SOURCE CODE INVENTORY", level=1)
    for rel in ["app.py", "src/train_nn.py", "src/train.py", "src/feature_extractor.py", "src/predict.py", "results/training_nn.log"]:
        fp = os.path.join(project_dir, rel)
        if os.path.exists(fp):
            sz = os.path.getsize(fp)
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                lines = sum(1 for _ in f)
            add_bullet(doc, f"{rel} ({sz:,} bytes, {lines:,} lines)")

    out_path = os.path.join(project_dir, "SENTINEL_AI_PBL_Report.docx")
    try:
        doc.save(out_path)
        print(f"Report DOCX saved at: {out_path}")
    except PermissionError:
        alt_path = os.path.join(project_dir, "SENTINEL_AI_PBL_Report_updated.docx")
        doc.save(alt_path)
        print(f"DOCX locked; saved updated DOCX at: {alt_path}")

    build_pdf(project_dir, curves_path, cm_path, arch_path)


def _ascii(s: str) -> str:
    return (
        s.replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2022", "*")
        .replace("\u2265", ">=")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2019", "'")
    )


class ReportPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8.5)
            self.set_text_color(100, 116, 139)
            self.cell(0, 8, "SENTINEL AI -- Zero-Day Phishing & Malicious URL Detection (PBL Report)", align="R", new_x="LMARGIN", new_y="NEXT")

    def footer(self):
        if self.page_no() > 1:
            self.set_y(-14)
            self.set_font("Helvetica", "I", 8.5)
            self.set_text_color(100, 116, 139)
            self.cell(0, 8, f"Page {self.page_no()}", align="C")


def build_pdf(project_dir: str, curves_path: str, cm_path: str, arch_path: str):
    pdf = ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(20, 18, 20)

    def h1(txt: str):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(0, 8, _ascii(txt), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(30, 41, 59)
        pdf.line(20, pdf.get_y(), 190, pdf.get_y())
        pdf.ln(3)

    def h2(txt: str):
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 7, _ascii(txt), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def body(txt: str, bold_prefix: str = ""):
        pdf.set_font("Helvetica", "", 10.5)
        pdf.set_text_color(30, 41, 59)
        full = (bold_prefix + txt) if bold_prefix else txt
        pdf.multi_cell(0, 5.8, _ascii(full), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    def bullet(txt: str):
        pdf.set_font("Helvetica", "", 10.2)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5.5, _ascii(f"  - {txt}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def table(headers, rows, widths):
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(30, 41, 59)
        pdf.set_text_color(255, 255, 255)
        for h, w in zip(headers, widths):
            pdf.cell(w, 7, _ascii(h), border=1, fill=True)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8.8)
        pdf.set_text_color(15, 23, 42)
        for idx, row in enumerate(rows):
            fill = idx % 2 == 1
            pdf.set_fill_color(248, 250, 252)
            for val, w in zip(row, widths):
                pdf.cell(w, 6.5, _ascii(val)[:42], border=1, fill=fill)
            pdf.ln()
        pdf.ln(4)

    # Title Page
    pdf.add_page()
    pdf.ln(16)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(0, 7, "A PROJECT BASED LEARNING (PBL) REPORT ON", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 17)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(0, 9, "SENTINEL AI -- ZERO-DAY PHISHING & MALICIOUS URL DETECTION USING DEEP LEARNING & ML ANALYTICS", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6.5, "SUBMITTED TO THE SAVITRIBAI PHULE PUNE UNIVERSITY, PUNE\nIN PARTIAL FULFILLMENT OF THE REQUIREMENTS FOR THE DEGREE OF\nBACHELOR OF ENGINEERING (Artificial Intelligence & Machine Learning)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(12)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.multi_cell(0, 7, "SUBMITTED BY\nTEAM THE SCABBARDS (DIV: C_C1)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.multi_cell(
        0, 7,
        "1. PREMKUMAR JHA (Roll No: AM2317)\n"
        "2. MOHAN DUKARE (Roll No: AM2311)\n"
        "3. ADITYA DHANURE (Roll No: AM2309)\n"
        "4. VEDANT JADHAV (Roll No: AM2316)\n"
        "5. ATHARVA GOSAVI (Roll No: AM2315)",
        align="C", new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(10)
    pdf.multi_cell(0, 7, "UNDER THE GUIDANCE OF\nProf. Kajal Gauddab\n(Assistant Professor, Dept. of AIML)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(14)
    pdf.set_font("Helvetica", "B", 11)
    pdf.multi_cell(0, 6.5, "DEPARTMENT OF ARTIFICIAL INTELLIGENCE & MACHINE LEARNING (AIML)\nZEAL COLLEGE OF ENGINEERING & RESEARCH, NARHE, PUNE - 411041\nSAVITRIBAI PHULE PUNE UNIVERSITY\n2026 - 2027", align="C", new_x="LMARGIN", new_y="NEXT")

    # Certificate & Acknowledgement
    pdf.add_page()
    h1("CERTIFICATE")
    body(
        "This is to certify that the Project Based Learning (PBL) report entitled "
        "\"SENTINEL AI -- ZERO-DAY PHISHING & MALICIOUS URL DETECTION USING DEEP LEARNING & ML ANALYTICS\" "
        "submitted by PREMKUMAR JHA (AM2317), MOHAN DUKARE (AM2311), ADITYA DHANURE (AM2309), VEDANT JADHAV (AM2316), and ATHARVA GOSAVI (AM2315) "
        "of Team THE SCABBARDS (Div: C_C1) is a bonafide record of work carried out under the supervision and guidance of "
        "Prof. Kajal Gauddab in the Department of Artificial Intelligence & Machine Learning, Zeal College of Engineering & Research, "
        "Narhe, Pune, affiliated to Savitribai Phule Pune University, during the academic year 2026-2027."
    )
    pdf.ln(8)
    table(
        ["Project Guide", "Mini Project Coordinator", "Head of Department (AIML)"],
        [["Prof. Kajal Gauddab (AIML)", "Mini Project Coordinator", "Head of Department (AIML)"]],
        [56, 57, 57],
    )
    h1("ACKNOWLEDGEMENT")
    body(
        "It gives us immense pleasure and satisfaction to present this Project Based Learning report on "
        "\"SENTINEL AI -- Zero-Day Phishing & Malicious URL Detection Using Deep Learning & ML Analytics\". "
        "We express our sincere gratitude to our project guide Prof. Kajal Gauddab (Assistant Professor, Department of AIML) "
        "for her invaluable guidance, technical insights, and continuous encouragement throughout this project."
    )
    body("Submitted By: PREMKUMAR JHA (AM2317), MOHAN DUKARE (AM2311), ADITYA DHANURE (AM2309), VEDANT JADHAV (AM2316) -- Dept. of AIML")

    # Abstract
    pdf.add_page()
    h1("ABSTRACT")
    body(
        "Phishing attacks, smishing SMS lures, deceptive emails, and credential-harvesting web pages account for a majority of modern cybersecurity breaches. "
        "Static URL blacklists fail to block newly registered zero-day phishing domains, and over 80% of modern phishing sites adopt HTTPS certificates.",
        bold_prefix="Context & Problem: "
    )
    body(
        "SENTINEL AI combines a 19-feature lexical and Shannon-entropy extractor (src/feature_extractor.py) with two GPU-accelerated models: "
        "(1) an XGBoost CUDA classifier trained on 813,092 deduplicated real-world URLs, and (2) a PyTorch hybrid neural network (PhishingNeuralNet) "
        "combining multi-scale 1D Character Convolutions (kernels 3, 5, 7) with a 4,096-dimensional character n-gram MLP (1,231,233 trainable parameters) "
        "trained for 100 epochs on 77,438 deduplicated multi-vector samples (URLs, emails, SMS, and HTML). A dark olive-black Streamlit web interface (app.py) "
        "provides real-time threat scanning, animated stage telemetry, and backend-verified security checks.",
        bold_prefix="Proposed Solution: "
    )
    body(
        "On 162,619 unseen URLs, XGBoost GPU achieved 89.44% accuracy and 0.9627 ROC-AUC in 3.30 seconds. "
        "On 15,488 unseen multi-vector validation samples, the 100-epoch PhishingNeuralNet achieved 95.56% accuracy, 95.28% precision, "
        "94.08% recall, 0.9467 F1-Score, and 0.9860 ROC-AUC.",
        bold_prefix="Results & Conclusion: "
    )

    # Chapters 1-4
    pdf.add_page()
    h1("CHAPTER 1: INTRODUCTION")
    h2("1.1 Project Overview & Motivation")
    body(
        "SENTINEL AI is a full-stack AI-powered phishing and malicious URL detection platform built in Python, PyTorch, XGBoost, and Streamlit. "
        "It inspects raw URLs, email text, SMS messages, and HTML login snippets in real time without relying on external blacklists."
    )
    h2("1.2 Objectives")
    bullet("Engineer a 19-feature lexical and Shannon-entropy extractor with scheme normalization to eliminate bare-domain bias.")
    bullet("Train and benchmark GPU-accelerated XGBoost (813k+ URLs) and a 100-epoch PyTorch hybrid neural network (77k+ multi-vector samples).")
    bullet("Deliver a CLI inspector (src/predict.py) and a production-grade Streamlit web application (app.py) backed strictly by real model outputs.")
    h2("1.3 Hardware & Software Requirements")
    table(
        ["Component", "Specification Used & Verified"],
        [
            ["Processor (CPU)", "13th Gen Intel Core i5-13420H"],
            ["Graphics (GPU)", "NVIDIA GeForce RTX 3050 A Laptop GPU (4,094 MiB VRAM)"],
            ["System Memory (RAM)", "15.64 GB"],
            ["Software Stack", "Python 3.13, PyTorch 2.14.1+cu126, XGBoost 3.4.1, Streamlit 1.68.0"],
        ],
        [52, 118],
    )

    h1("CHAPTER 2: LITERATURE SURVEY")
    table(
        ["Sr.", "Author / Work", "Methodology", "Dataset", "Accuracy"],
        [
            ["1", "M. Zeeshan et al.", "Deep Learning, LSTM", "UNSW-NB15, Bot-IoT", "97.10%"],
            ["2", "O. K. Sahingoz et al.", "Random Forest, Lexical NLP", "UNB ISCX-URL2016", "97.98%"],
            ["3", "A. Al-Ahmadi et al.", "Bi-LSTM Binary Classifier", "Kaggle Phishing Bench", "98.12%"],
            ["4", "R. S. Rao & A. R. Pais", "Heuristic Rules + SVM", "UCI Repository", "96.80%"],
            ["5", "Proposed (SENTINEL AI)", "Char-CNN + N-Gram MLP", "phishing-dataset (77.4k)", "95.56% (0.986 AUC)"],
        ],
        [12, 42, 45, 42, 29],
    )

    # Chapters 3-5
    pdf.add_page()
    h1("CHAPTER 3 & 4: SYSTEM MODELING & ARCHITECTURE")
    body(
        "Inspection of data/phishing-dataset/urls.json (835,697 rows) revealed a scheme bias where 88.3% of benign URLs lacked an explicit http/https prefix "
        "versus 55.0% of phishing URLs. src/feature_extractor.py normalizes away the explicit scheme before computing length and delimiter features, "
        "and duplicates are removed prior to stratified 80/20 splitting."
    )
    block_path = os.path.join(project_dir, "results", "sentinel_block_diagram.png")
    if os.path.exists(block_path):
        pdf.image(block_path, x=20, w=170)
        pdf.ln(2)
    pdf.image(arch_path, x=20, w=170)
    pdf.ln(3)

    h1("CHAPTER 5 & 6: IMPLEMENTATION & VERIFICATION")
    table(
        ["Module", "Responsibility"],
        [
            ["src/feature_extractor.py", "19 scheme-normalized lexical, structural, keyword & entropy features"],
            ["src/train.py", "Logistic Regression & 100-round GPU XGBoost on 813,092 URLs"],
            ["src/train_nn.py", "1.23M-param PyTorch PhishingNeuralNet (100 epochs CUDA)"],
            ["src/predict.py", "Unified CLI & Python API loader (nn.pt + .joblib fallback)"],
            ["app.py", "SENTINEL AI Streamlit web platform (#0B0D09 / #171D12 / #C5F56A)"],
        ],
        [50, 120],
    )
    table(
        ["Test Case", "Sample Input", "Expected", "Observed Output"],
        [
            ["TC-01", "https://github.com/torvalds/linux", "BENIGN", "BENIGN (100.0% conf)"],
            ["TC-02", "https://www.google.com/search?q=ml", "BENIGN", "BENIGN (100.0% conf)"],
            ["TC-03", "http://paypal.account-verify-security...", "PHISHING", "PHISHING (100.0% conf)"],
            ["TC-04", "http://192.168.1.105:8080/secure-login...", "PHISHING", "PHISHING (100.0% conf)"],
            ["TC-05", "https://scikit-learn.org/stable/...", "BENIGN", "BENIGN (99.87% conf)"],
        ],
        [18, 72, 26, 54],
    )

    # Chapter 7 & 8
    pdf.add_page()
    h1("CHAPTER 7: RESULTS & PERFORMANCE ANALYSIS")
    table(
        ["Model", "Dataset", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
        [
            ["Logistic Regression", "urls.json (813k)", "78.57%", "--", "--", "0.7742", "0.8712"],
            ["XGBoost GPU (100 rnd)", "urls.json (813k)", "89.44%", "91.46%", "85.31%", "0.8828", "0.9627"],
            ["PhishingNeuralNet (100ep)", "combined_reduced", "95.56%", "95.28%", "94.08%", "0.9467", "0.9860"],
        ],
        [44, 34, 18, 19, 17, 17, 21],
    )
    pdf.image(curves_path, x=20, w=170)
    pdf.ln(3)
    pdf.image(cm_path, x=20, w=170)

    pdf.add_page()
    h1("CHAPTER 8: CONCLUSION, LIMITATIONS & REFERENCES")
    body(
        "SENTINEL AI bridges lightweight lexical analysis and deep character-level representation learning, achieving 95.56% validation accuracy "
        "and 0.9860 ROC-AUC across URLs, emails, SMS, and HTML payloads."
    )
    h2("Limitations & Future Work")
    bullet("Current checks are purely lexical and content-based; live WHOIS, DNS/ASN, and TLS certificate chain queries are not performed.")
    bullet("Future work includes FastAPI REST microservice deployment, browser extension integration, and optional WHOIS/DNS enrichment.")
    h2("References")
    bullet("[1] E. Alvarado, 'Phishing Datasets (ealvaradob/phishing-dataset),' Hugging Face, 2024.")
    bullet("[2] A. Paszke et al., 'PyTorch: An Imperative Style, High-Performance Deep Learning Library,' NeurIPS, 2019.")
    bullet("[3] T. Chen and C. Guestrin, 'XGBoost: A Scalable Tree Boosting System,' ACM SIGKDD, 2016.")
    bullet("[4] O. K. Sahingoz et al., 'Machine learning based phishing detection from URLs,' Expert Systems with Applications, 2019.")

    pdf_out = os.path.join(project_dir, "SENTINEL_AI_PBL_Report.pdf")
    pdf.output(pdf_out)
    print(f"Report PDF saved at: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")


if __name__ == "__main__":
    proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_report(proj)
