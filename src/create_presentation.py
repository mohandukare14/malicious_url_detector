import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BG = RGBColor(255, 255, 255)      # #FFFFFF Pure White
CARD = RGBColor(244, 244, 245)    # #F4F4F5 Soft Light Gray
BORDER = RGBColor(212, 212, 216)  # #D4D4D8 Crisp Gray Border
ACCENT = RGBColor(17, 17, 17)     # #111111 Deep Black Accent
TEXT = RGBColor(24, 24, 27)       # #18181B Charcoal Black Text
MUTED = RGBColor(82, 82, 91)      # #52525B Slate Gray
WHITE = RGBColor(255, 255, 255)


def set_bg(slide):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG


def add_header(slide, kicker: str, title: str, slide_num: int):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.45), Inches(0.55), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(1.25), Inches(0.32), Inches(9.5), Inches(0.35))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = kicker.upper()
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = ACCENT

    tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.68), Inches(11.8), Inches(0.65))
    tf2 = tb2.text_frame
    p2 = tf2.paragraphs[0]
    r2 = p2.add_run()
    r2.text = title
    r2.font.size = Pt(28)
    r2.font.bold = True
    r2.font.color.rgb = TEXT

    # Slide number
    tb3 = slide.shapes.add_textbox(Inches(12.1), Inches(6.95), Inches(0.8), Inches(0.35))
    p3 = tb3.text_frame.paragraphs[0]
    p3.alignment = PP_ALIGN.RIGHT
    r3 = p3.add_run()
    r3.text = f"{slide_num:02d}"
    r3.font.size = Pt(11)
    r3.font.bold = True
    r3.font.color.rgb = MUTED


def add_card(slide, left, top, width, height, title=None, bullets=None, accent_border=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD
    shape.line.color.rgb = ACCENT if accent_border else BORDER
    shape.line.width = Pt(1.5 if accent_border else 1.0)

    if title or bullets:
        tb = slide.shapes.add_textbox(Inches(left + 0.25), Inches(top + 0.2), Inches(width - 0.5), Inches(height - 0.35))
        tf = tb.text_frame
        tf.word_wrap = True
        first = True
        if title:
            p = tf.paragraphs[0]
            first = False
            p.space_after = Pt(8)
            r = p.add_run()
            r.text = title
            r.font.size = Pt(16)
            r.font.bold = True
            r.font.color.rgb = ACCENT
        if bullets:
            for b in bullets:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_after = Pt(6)
                r = p.add_run()
                r.text = f"•  {b}"
                r.font.size = Pt(13.5)
                r.font.color.rgb = TEXT
    return shape


def add_kpi_card(slide, left, top, width, height, value: str, label: str):
    add_card(slide, left, top, width, height, accent_border=True)
    tb = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.22), Inches(width - 0.3), Inches(height - 0.35))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = value
    r1.font.size = Pt(28)
    r1.font.bold = True
    r1.font.color.rgb = ACCENT

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = label
    r2.font.size = Pt(12)
    r2.font.color.rgb = MUTED


def add_table(slide, left, top, width, height, headers, rows):
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i + 1, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD if r_i % 2 == 0 else BG
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.size = Pt(11.5)
            r.font.color.rgb = TEXT


def build_ppt(project_dir: str):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: Title Slide
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_card(s1, 0.8, 0.8, 11.73, 5.9, accent_border=True)
    tb = s1.shapes.add_textbox(Inches(1.3), Inches(1.35), Inches(10.7), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.space_after = Pt(10)
    r0 = p0.add_run()
    r0.text = "ZEAL COLLEGE OF ENGINEERING & RESEARCH, NARHE, PUNE  |  DEPT. OF AIML (2026-2027)"
    r0.font.size = Pt(12)
    r0.font.bold = True
    r0.font.color.rgb = ACCENT

    p1 = tf.add_paragraph()
    p1.space_after = Pt(12)
    r1 = p1.add_run()
    r1.text = "SENTINEL AI\nZero-Day Phishing & Malicious URL Detection"
    r1.font.size = Pt(36)
    r1.font.bold = True
    r1.font.color.rgb = TEXT

    p2 = tf.add_paragraph()
    p2.space_after = Pt(22)
    r2 = p2.add_run()
    r2.text = "Multi-Vector Deep Learning (Char-CNN + N-Gram MLP) & GPU Gradient Boosting"
    r2.font.size = Pt(17)
    r2.font.color.rgb = MUTED

    p3 = tf.add_paragraph()
    r3 = p3.add_run()
    r3.text = (
        "Team THE SCABBARDS (Div: C_C1)   •   Guide: Prof. Kajal Gauddab\n"
        "PREMKUMAR JHA (AM2317) | MOHAN DUKARE (AM2311) | ADITYA DHANURE (AM2309) | VEDANT JADHAV (AM2316) | ATHARVA GOSAVI (AM2315)"
    )
    r3.font.size = Pt(13)
    r3.font.bold = True
    r3.font.color.rgb = ACCENT

    # SLIDE 2: Problem Statement & Motivation
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 / Context", "Problem Statement & Motivation", 2)
    add_card(s2, 0.6, 1.65, 5.9, 2.5, "Why Static Blacklists Fail", [
        "Blocklists only flag domains after victims are already compromised.",
        "Attackers spin up disposable zero-day domains in minutes.",
        "Typosquatting & homoglyphs bypass simple string matching.",
    ])
    add_card(s2, 6.8, 1.65, 5.9, 2.5, "Why HTTPS Is Not Enough", [
        "Over 80% of modern phishing sites use valid TLS/SSL certificates.",
        "Green padlock icons no longer guarantee site legitimacy.",
        "Need real-time content & structural inspection before clicking.",
    ])
    add_card(s2, 0.6, 4.45, 12.1, 2.2, "Multi-Vector Threat Landscape", [
        "Phishing attacks span URLs, SMS (smishing), corporate emails, and HTML credential-harvesting forms.",
        "Goal: Build a fast, offline-capable AI engine delivering sub-millisecond risk verdicts without external API delays.",
    ], accent_border=True)

    # SLIDE 3: Project Objectives
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 / Goals", "Project Objectives", 3)
    add_card(s3, 0.6, 1.65, 5.9, 2.45, "1. De-Biased Feature Engineering", [
        "Extract 19 lexical, structural, keyword, and Shannon-entropy signals.",
        "Eliminate bare-domain vs. http/https scheme collection bias.",
    ])
    add_card(s3, 6.8, 1.65, 5.9, 2.45, "2. GPU-Accelerated ML & DL", [
        "Benchmark XGBoost CUDA on 813,092 unique real-world URLs.",
        "Train a 100-epoch PyTorch hybrid neural network on 77,438 multi-vector samples.",
    ])
    add_card(s3, 0.6, 4.4, 5.9, 2.45, "3. Honest Evaluation", [
        "Deduplicate URLs/texts before 80/20 stratified splitting to prevent leakage.",
        "Verify on unseen synthetic and multi-modal test sets.",
    ])
    add_card(s3, 6.8, 4.4, 5.9, 2.45, "4. Production Web & CLI Delivery", [
        "Build a unified Python inference API & CLI tool (src/predict.py).",
        "Deploy a minimal dark-cyber Streamlit scanner (app.py).",
    ])

    # SLIDE 4: Datasets & Bias Discovery
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 / Data Engineering", "Real-World Datasets & Scheme Bias Fix", 4)
    add_kpi_card(s4, 0.6, 1.65, 3.8, 1.55, "813,092", "Unique Normalized URLs (urls.json)")
    add_kpi_card(s4, 4.75, 1.65, 3.8, 1.55, "77,438", "Unique Multi-Vector Samples (combined_reduced)")
    add_kpi_card(s4, 8.9, 1.65, 3.8, 1.55, "88.3%", "Benign URLs in urls.json Lacked Scheme")
    add_card(s4, 0.6, 3.55, 12.1, 3.15, "Critical Data Quality Discovery & Remediation", [
        "Source: ealvaradob/phishing-dataset (compiled from JPCERT, Kaggle, GitHub, PhishTank, Enron, SMS/HTML feeds).",
        "Bias Found: 88.3% of benign URLs in urls.json were bare domains vs. 55.0% of phishing URLs.",
        "Impact if Unfixed: A naive model learns that 'https://' means phishing!",
        "Fix Applied: Strip http:// and https:// before computing length/slash features and drop is_https from XGBoost training.",
    ], accent_border=True)

    # SLIDE 5: Feature Engineering
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 / Feature Pipeline", "19 Lexical & Statistical Features (feature_extractor.py)", 5)
    add_card(s5, 0.6, 1.65, 3.85, 4.9, "Structural & Length", [
        "url_length (scheme-normalized)",
        "domain_length & path_length",
        "subdomain_count",
        "count_dots, count_hyphens",
        "count_slashes, count_underscores",
        "count_questions, count_equals",
        "count_at, count_ampersand",
    ])
    add_card(s5, 4.73, 1.65, 3.85, 4.9, "Obfuscation & Entropy", [
        "domain_entropy (Shannon H)",
        "url_entropy (Shannon H)",
        "digit_ratio (digits / length)",
        "has_ip (IPv4 regex match)",
        "Detects DGA-like random domains and numeric IP traps.",
    ])
    add_card(s5, 8.86, 1.65, 3.85, 4.9, "Threat Indicators", [
        "keyword_hits (26 phishing terms: login, verify, bank, paypal, token, etc.)",
        "is_shortener (bit.ly, tinyurl.com, t.co, cutt.ly, etc.)",
        "is_https (extracted for UI display only)",
    ], accent_border=True)

    # SLIDE 6: System Block Diagram
    s6_blk = prs.slides.add_slide(blank)
    set_bg(s6_blk)
    add_header(s6_blk, "05 / Block Diagram", "SENTINEL AI System Block Diagram", 6)
    block_path = os.path.join(project_dir, "results", "sentinel_block_diagram.png")
    s6_blk.shapes.add_picture(block_path, Inches(0.8), Inches(1.55), width=Inches(11.7))

    # SLIDE 7: System Architecture
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "06 / Architecture", "End-to-End Neural Detection Pipeline", 7)
    arch_path = os.path.join(project_dir, "results", "sentinel_architecture.png")
    s6.shapes.add_picture(arch_path, Inches(0.8), Inches(1.6), width=Inches(11.7))

    # SLIDE 7: Model 1 — XGBoost GPU
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 / Tabular ML", "Model 1: GPU-Accelerated XGBoost (urls.json)", 7)
    add_kpi_card(s7, 0.6, 1.65, 2.85, 1.5, "89.44%", "Test Accuracy (162,619 URLs)")
    add_kpi_card(s7, 3.68, 1.65, 2.85, 1.5, "0.9627", "Test ROC-AUC")
    add_kpi_card(s7, 6.76, 1.65, 2.85, 1.5, "3.30s", "100-Round GPU Train Time")
    add_kpi_card(s7, 9.84, 1.65, 2.85, 1.5, "0.8806", "5-Fold CV Mean F1")
    add_card(s7, 0.6, 3.45, 12.1, 3.25, "Key Insights from XGBoost GPU (RTX 3050 A)", [
        "Hardware: NVIDIA GeForce RTX 3050 A (4 GB VRAM) using tree_method='hist', device='cuda'.",
        "Precision: 91.46% | Recall: 85.31% | F1-Score: 0.8828 (vs. Logistic Regression baseline: 78.57% Acc, 0.8712 AUC).",
        "Top Discriminative Features: keyword_hits (30.18%), count_slashes (22.75%), path_length (5.73%), subdomain_count (5.47%).",
        "Limitation: Lexical-only URL features cannot classify multi-sentence SMS, emails, or HTML pages.",
    ])

    # SLIDE 8: Model 2 — PyTorch PhishingNeuralNet
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 / Deep Learning", "Model 2: PyTorch PhishingNeuralNet (Multi-Vector)", 8)
    add_card(s8, 0.6, 1.65, 5.9, 5.05, "Dual-Branch Architecture (1,231,233 Params)", [
        "Branch 1 (Char-CNN): Embedding(128, 48) over 512 ASCII chars -> 3 parallel Conv1d layers (kernels 3, 5, 7; 128 channels each) + BatchNorm + AdaptiveMaxPool.",
        "Branch 2 (N-Gram MLP): HashingVectorizer (3-5 char n-grams, 4,096 dims, L2-normalized) -> Linear(4096, 256) + BatchNorm + ReLU + Dropout(0.3).",
        "Fusion Head: Concat(384 + 256) -> Linear(640, 128) -> ReLU -> Dropout(0.3) -> Linear(128, 1) logit.",
    ], accent_border=True)
    add_card(s8, 6.8, 1.65, 5.9, 5.05, "100-Epoch CUDA Training Setup", [
        "Dataset: combined_reduced.json (77,438 unique samples: URLs, emails, SMS, HTML).",
        "Split: 80% Train (61,950) / 20% Validation (15,488), stratified.",
        "Optimizer: AdamW (lr=1.5e-3, weight_decay=1e-4) + CosineAnnealingLR.",
        "Precision: Mixed precision (torch.amp.autocast fp16) + BCEWithLogitsLoss.",
        "Best Checkpoint saved at Epoch 62 to models/phishing_detector_nn.pt.",
    ])

    # SLIDE 9: Training Convergence
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "08 / Training Telemetry", "100-Epoch Convergence Curves (training_nn.log)", 9)
    curves_path = os.path.join(project_dir, "results", "nn_training_curves.png")
    s9.shapes.add_picture(curves_path, Inches(0.8), Inches(1.6), width=Inches(11.7))

    # SLIDE 10: Results & Comparison
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "09 / Evaluation", "Final Model Performance & Confusion Matrix", 10)
    add_table(
        s10, 0.6, 1.5, 12.1, 1.65,
        ["Model", "Dataset", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"],
        [
            ["Logistic Regression (Baseline)", "urls.json (813k)", "78.57%", "—", "—", "0.7742", "0.8712"],
            ["XGBoost GPU (100 rounds)", "urls.json (813k)", "89.44%", "91.46%", "85.31%", "0.8828", "0.9627"],
            ["PhishingNeuralNet (100 epochs)", "combined_reduced (77.4k)", "95.56%", "95.28%", "94.08%", "0.9467", "0.9860"],
        ],
    )
    cm_path = os.path.join(project_dir, "results", "nn_confusion_matrix.png")
    s10.shapes.add_picture(cm_path, Inches(1.1), Inches(3.35), width=Inches(11.1))

    # SLIDE 11: Live Web Platform & CLI Verification
    s11 = prs.slides.add_slide(blank)
    set_bg(s11)
    add_header(s11, "10 / Product & Demo", "SENTINEL AI Web Platform & CLI Verification", 11)
    add_card(s11, 0.6, 1.65, 5.9, 5.0, "SENTINEL AI Streamlit UI (app.py)", [
        "Dark olive-black SaaS aesthetic (#0B0D09 / #171D12 / #C5F56A).",
        "4-vector mode switcher: URL Link, Email, SMS, HTML.",
        "5-stage animated scanning beam & real-time progress ring.",
        "Strict backend honesty: shows only verified neural score & 6 lexical checks (no fabricated SSL/WHOIS).",
    ], accent_border=True)
    add_table(
        s11, 6.8, 1.65, 5.9, 3.4,
        ["Test Input", "Verdict", "Confidence"],
        [
            ["github.com/torvalds/linux", "SAFE", "100.00%"],
            ["google.com/search?q=ml", "SAFE", "100.00%"],
            ["scikit-learn.org/.../ensemble.html", "SAFE", "99.87%"],
            ["paypal.account-verify...login.php", "PHISHING", "100.00%"],
            ["192.168.1.105:8080/secure-login...", "PHISHING", "100.00%"],
            ["chase.online-account-recovery...", "PHISHING", "100.00%"],
        ],
    )
    add_card(s11, 6.8, 5.25, 5.9, 1.4, "Launch Commands", [
        "Web: .\\.venv\\Scripts\\python.exe -m streamlit run app.py",
        "CLI: .\\.venv\\Scripts\\python.exe src\\predict.py \"<url>\"",
    ])

    # SLIDE 12: Limitations & Future Scope
    s12 = prs.slides.add_slide(blank)
    set_bg(s12)
    add_header(s12, "11 / Roadmap", "Limitations & Future Scope", 12)
    add_card(s12, 0.6, 1.7, 5.9, 4.9, "Current Limitations", [
        "Content & lexical analysis only: does not query live WHOIS domain age or DNS/ASN reputation.",
        "Protocol check is lexical (https:// prefix), not a live TLS handshake.",
        "4 GB VRAM requires compact char length (512 chars) vs. full-page Transformers.",
    ])
    add_card(s12, 6.8, 1.7, 5.9, 4.9, "Future Enhancements", [
        "FastAPI REST microservice for enterprise gateway integration.",
        "Chrome / Edge browser extension for real-time link hovering alerts.",
        "Optional WHOIS domain-age & DNS lookup enrichment.",
        "Scheduled retraining pipeline on fresh PhishTank / OpenPhish feeds.",
    ], accent_border=True)

    # SLIDE 13: Conclusion & Q&A
    s13 = prs.slides.add_slide(blank)
    set_bg(s13)
    add_header(s13, "12 / Summary", "Conclusion & Demonstration", 13)
    add_card(s13, 0.8, 1.8, 11.73, 3.6, "Key Takeaways", [
        "Eliminated dataset scheme bias (88.3% bare-domain skew) via consistent URL normalization.",
        "Scaled from 1,500 synthetic URLs to 813k+ real-world URLs (XGBoost GPU) and 77.4k multi-vector samples (PyTorch).",
        "Achieved 95.56% validation accuracy and 0.9860 ROC-AUC with PhishingNeuralNet (1.23M parameters).",
        "Delivered a polished, responsive SENTINEL AI web scanner and verified CLI pipeline.",
    ], accent_border=True)
    tb = s13.shapes.add_textbox(Inches(0.8), Inches(5.75), Inches(11.73), Inches(0.9))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Thank You  •  Questions & Live Demo\nTeam THE SCABBARDS: PREMKUMAR JHA (AM2317) | MOHAN DUKARE (AM2311) | ADITYA DHANURE (AM2309) | VEDANT JADHAV (AM2316) | ATHARVA GOSAVI (AM2315)"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = ACCENT

    for fname in ("SENTINEL_AI_Presentation.pptx", "SENTINEL_AI_Presentation_updated.pptx", "SENTINEL_AI_Presentation_final.pptx"):
        out_path = os.path.join(project_dir, fname)
        try:
            prs.save(out_path)
            print(f"Presentation saved at: {out_path} ({os.path.getsize(out_path):,} bytes, {len(prs.slides)} slides)")
            break
        except PermissionError:
            continue


if __name__ == "__main__":
    proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_ppt(proj)
