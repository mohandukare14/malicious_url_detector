import os
import sys
import time
import html
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from predict import load_detector, inspect_url

st.set_page_config(
    page_title="SENTINEL AI — Phishing & Threat Detection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BG = "#0B0D09"
CARD = "#171D12"
ACCENT = "#C5F56A"
TEXT = "#F1F5EB"
BORDER = "#343F29"

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

#MainMenu, footer, header[data-testid="stHeader"] {
    visibility: hidden;
    height: 0;
}

@keyframes floatHero {
    0%, 100% { transform: translate3d(0, 0px, 0); }
    50% { transform: translate3d(0, -6px, 0); }
}
@keyframes ambientDrift {
    0%, 100% { transform: translate3d(0, 0, 0) scale(1); opacity: 0.7; }
    50% { transform: translate3d(16px, -10px, 0) scale(1.04); opacity: 0.95; }
}
@keyframes particleDrift {
    0%, 100% { transform: translate3d(0, 0, 0); opacity: 0.16; }
    50% { transform: translate3d(6px, -12px, 0); opacity: 0.42; }
}
@keyframes nodePulse {
    0%, 100% { opacity: 0.25; }
    50% { opacity: 0.6; }
}
@keyframes fadeSlideUp {
    from { opacity: 0; transform: translate3d(0, 14px, 0); }
    to { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes pulseRing {
    0% { box-shadow: 0 0 0 0 rgba(197, 245, 106, 0.35); }
    70% { box-shadow: 0 0 0 8px rgba(197, 245, 106, 0); }
    100% { box-shadow: 0 0 0 0 rgba(197, 245, 106, 0); }
}
@keyframes scanBeam {
    0% { top: 0%; opacity: 0.2; }
    50% { opacity: 0.9; }
    100% { top: 100%; opacity: 0.2; }
}
@keyframes spinRing {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

html {
    scroll-behavior: smooth;
}

.stApp {
    background:
        radial-gradient(ellipse 70% 34% at 50% -4%, rgba(197, 245, 106, 0.13) 0%, transparent 72%),
        radial-gradient(ellipse 50% 38% at 50% 28%, rgba(197, 245, 106, 0.055) 0%, transparent 70%),
        __BG__;
    color: __TEXT__;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    overflow-x: hidden;
}
.block-container {
    padding-top: 1rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1100px !important;
    position: relative;
    z-index: 2;
}

/* Ambient Background Grid & Node Network */
.bg-scene {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
}
.tech-grid {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(197, 245, 106, 0.03) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(197, 245, 106, 0.03) 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(ellipse 80% 70% at 50% 35%, rgba(0, 0, 0, 0.8) 15%, transparent 85%);
    -webkit-mask-image: radial-gradient(ellipse 80% 70% at 50% 35%, rgba(0, 0, 0, 0.8) 15%, transparent 85%);
}
.ambient-sweep {
    position: absolute;
    width: 560px;
    height: 340px;
    top: 10%;
    left: 50%;
    margin-left: -280px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(197, 245, 106, 0.07) 0%, transparent 70%);
    animation: ambientDrift 14s ease-in-out infinite;
    will-change: transform, opacity;
}
.node-mesh {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    opacity: 0.5;
}
.node-dot { animation: nodePulse 5.5s ease-in-out infinite; }
.tiny-particle {
    position: absolute;
    width: 2.5px;
    height: 2.5px;
    border-radius: 50%;
    background: __ACCENT__;
    box-shadow: 0 0 6px rgba(197, 245, 106, 0.5);
    animation: particleDrift 10s ease-in-out infinite;
    will-change: transform, opacity;
}
.tp-1 { top: 20%; left: 15%; }
.tp-2 { top: 38%; left: 10%; animation-delay: 1.5s; }
.tp-3 { top: 25%; right: 14%; animation-delay: 0.9s; }
.tp-4 { top: 60%; right: 11%; animation-delay: 2.4s; }
.tp-5 { bottom: 22%; left: 18%; animation-delay: 1.9s; }
.tp-6 { bottom: 26%; right: 20%; animation-delay: 3.1s; }
@media (max-width: 1024px) {
    .node-mesh { display: none; }
}

/* Floating Glassmorphism Navbar */
.sentinel-nav-wrap {
    position: sticky;
    top: 12px;
    z-index: 999;
    max-width: 980px;
    margin: 0 auto 2.2rem auto;
    padding: 0 20px;
    border-radius: 999px;
    background: rgba(23, 29, 18, 0.72);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid __BORDER__;
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.45);
}
.sentinel-nav {
    height: 58px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}
.nav-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    text-decoration: none !important;
    font-size: 0.98rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: __TEXT__ !important;
    white-space: nowrap;
}
.nav-brand span { color: __ACCENT__; }
.nav-links {
    display: flex;
    align-items: center;
    gap: 26px;
}
.nav-link {
    position: relative;
    text-decoration: none !important;
    font-size: 0.86rem;
    font-weight: 500;
    color: rgba(241, 245, 235, 0.72) !important;
    padding: 5px 2px;
    transition: color 0.2s ease;
    white-space: nowrap;
}
.nav-link::after {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    bottom: -2px;
    height: 1.5px;
    background: __ACCENT__;
    transform: scaleX(0);
    transform-origin: center;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}
.nav-link:hover, .nav-link.active {
    color: __ACCENT__ !important;
}
.nav-link:hover::after, .nav-link.active::after {
    transform: scaleX(1);
}
.nav-actions {
    display: flex;
    align-items: center;
    gap: 10px;
}
.nav-cta {
    text-decoration: none !important;
    background: __ACCENT__;
    color: __BG__ !important;
    border-radius: 999px;
    padding: 7px 16px;
    font-size: 0.82rem;
    font-weight: 700;
    white-space: nowrap;
    transition: transform 0.18s ease, box-shadow 0.2s ease;
}
.nav-cta:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(197, 245, 106, 0.28);
}
#nav-toggle { display: none; }
.nav-burger {
    display: none;
    flex-direction: column;
    justify-content: center;
    gap: 4.5px;
    width: 30px;
    height: 30px;
    cursor: pointer;
}
.nav-burger span {
    display: block;
    height: 2px;
    width: 100%;
    background: __TEXT__;
    border-radius: 2px;
    transition: transform 0.22s ease, opacity 0.2s ease;
}
.nav-mobile-drawer {
    display: none;
    flex-direction: column;
    gap: 8px;
    padding: 8px 4px 16px 4px;
    border-top: 1px solid __BORDER__;
}
@media (max-width: 820px) {
    .sentinel-nav-wrap { border-radius: 18px; }
    .nav-links, .nav-cta { display: none; }
    .nav-burger { display: flex; }
    #nav-toggle:checked ~ .nav-mobile-drawer {
        display: flex;
        animation: fadeSlideUp 0.2s ease-out;
    }
    #nav-toggle:checked + .sentinel-nav .nav-burger span:nth-child(1) {
        transform: translateY(6.5px) rotate(45deg);
    }
    #nav-toggle:checked + .sentinel-nav .nav-burger span:nth-child(2) {
        opacity: 0;
    }
    #nav-toggle:checked + .sentinel-nav .nav-burger span:nth-child(3) {
        transform: translateY(-6.5px) rotate(-45deg);
    }
}

/* Pills Mode Switcher */
div[data-testid="stButtonGroup"] {
    display: flex !important;
    justify-content: center !important;
    margin-bottom: 8px !important;
}
div[data-testid="stButtonGroup"] > div {
    display: flex !important;
    justify-content: center !important;
    flex-wrap: wrap !important;
    gap: 10px !important;
}
button[data-testid="stBaseButton-pills"] {
    background: __CARD__ !important;
    color: __TEXT__ !important;
    border: 1px solid __BORDER__ !important;
    border-radius: 999px !important;
    padding: 7px 17px !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    transition: transform 0.2s ease, border-color 0.2s ease !important;
}
button[data-testid="stBaseButton-pills"]:hover {
    transform: translateY(-1px) !important;
    border-color: __ACCENT__ !important;
}
button[data-testid="stBaseButton-pills"] p,
button[data-testid="stBaseButton-pills"] span { color: __TEXT__ !important; }
button[data-testid="stBaseButton-pillsActive"] {
    background: __ACCENT__ !important;
    color: __BG__ !important;
    border: 1px solid __ACCENT__ !important;
    border-radius: 999px !important;
    padding: 7px 17px !important;
    font-size: 0.88rem !important;
    font-weight: 700 !important;
    box-shadow: 0 6px 20px rgba(197, 245, 106, 0.22) !important;
}
button[data-testid="stBaseButton-pillsActive"] p,
button[data-testid="stBaseButton-pillsActive"] span { color: __BG__ !important; }

/* Cinematic Hero */
.hero-wrap {
    text-align: center;
    max-width: 740px;
    margin: 22px auto 0 auto;
    animation: fadeSlideUp 0.45s ease-out;
}
.hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 14px;
    border-radius: 999px;
    background: rgba(23, 29, 18, 0.85);
    border: 1px solid __BORDER__;
    box-shadow: inset 0 1px 0 rgba(241, 245, 235, 0.06);
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: __ACCENT__;
    margin-bottom: 20px;
}
.eyebrow-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: __ACCENT__;
    box-shadow: 0 0 8px __ACCENT__;
}
.hero-svg-float {
    display: block;
    margin: 0 auto 10px auto;
    animation: floatHero 4.8s ease-in-out infinite;
    filter: drop-shadow(0 16px 28px rgba(0, 0, 0, 0.55));
}
.hero-headline {
    font-size: clamp(2.6rem, 5.5vw, 4rem);
    font-weight: 800;
    background: linear-gradient(180deg, #F1F5EB 20%, rgba(241, 245, 235, 0.72) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.04em;
    line-height: 1.05;
    margin: 10px 0 16px 0;
}
.hero-headline span {
    background: none;
    -webkit-text-fill-color: __ACCENT__;
    color: __ACCENT__;
}
.hero-subtitle {
    font-size: 1.06rem;
    font-weight: 400;
    color: rgba(241, 245, 235, 0.66);
    line-height: 1.6;
    max-width: 560px;
    margin: 0 auto 30px auto;
}

/* Search Pill */
div[data-testid="stForm"] {
    background: __CARD__;
    border: 1.5px solid __BORDER__;
    border-radius: 999px !important;
    padding: 6px 8px 6px 20px !important;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.48);
    max-width: 660px;
    margin: 0 auto;
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}
div[data-testid="stForm"]:focus-within {
    border-color: __ACCENT__ !important;
    box-shadow: 0 14px 40px rgba(197, 245, 106, 0.14), 0 0 0 3px rgba(197, 245, 106, 0.08) !important;
    transform: translateY(-1px);
}
div[data-testid="stForm"] div[data-testid="stTextInput"] > div > div {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
div[data-testid="stForm"] input {
    color: __TEXT__ !important;
    font-size: 0.98rem !important;
    background: transparent !important;
}
div[data-testid="stForm"] input::placeholder { color: rgba(241, 245, 235, 0.42) !important; }
div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
    background-color: __ACCENT__ !important;
    border: none !important;
    border-radius: 999px !important;
    color: __BG__ !important;
    font-weight: 800 !important;
    height: 44px !important;
    width: 44px !important;
    min-width: 44px !important;
    padding: 0 !important;
    float: right;
    transition: transform 0.18s ease, box-shadow 0.18s ease !important;
}
div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover {
    transform: scale(1.06);
    box-shadow: 0 0 18px rgba(197, 245, 106, 0.35);
}

.trust-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 9px;
    margin-top: 16px;
    font-size: 0.86rem;
    color: rgba(241, 245, 235, 0.72);
}
.trust-dot {
    width: 17px;
    height: 17px;
    border-radius: 50%;
    background: __ACCENT__;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    animation: pulseRing 2.6s infinite;
}

/* Scanner & Result Cards */
.scanner-card {
    position: relative;
    max-width: 660px;
    margin: 26px auto 0 auto;
    background: __CARD__;
    border: 1.5px solid __ACCENT__;
    border-radius: 20px;
    padding: 24px 26px;
    overflow: hidden;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
    animation: fadeSlideUp 0.3s ease-out;
}
.scan-beam {
    position: absolute;
    left: 0;
    right: 0;
    height: 2.5px;
    background: linear-gradient(90deg, transparent 0%, __ACCENT__ 50%, transparent 100%);
    box-shadow: 0 0 16px 3px rgba(197, 245, 106, 0.45);
    animation: scanBeam 1.6s linear infinite;
}
.scanner-header {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 18px;
}
.spinner-ring {
    width: 44px;
    height: 44px;
    flex-shrink: 0;
    border-radius: 50%;
    border: 3px solid rgba(197, 245, 106, 0.16);
    border-top-color: __ACCENT__;
    animation: spinRing 0.85s linear infinite;
}
.scanner-title { font-size: 1.1rem; font-weight: 800; color: __TEXT__; }
.scanner-target {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.82rem;
    color: __ACCENT__;
    word-break: break-all;
}
.stage-list { display: flex; flex-direction: column; gap: 8px; }
.stage-row {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.88rem;
    padding: 7px 12px;
    border-radius: 10px;
    background: rgba(11, 13, 9, 0.45);
}
.stage-done { color: __ACCENT__; font-weight: 600; }
.stage-active { color: __TEXT__; border: 1px solid rgba(197, 245, 106, 0.35); font-weight: 700; }
.stage-wait { color: rgba(241, 245, 235, 0.38); }

.result-card {
    max-width: 660px;
    margin: 26px auto 14px auto;
    background: __CARD__;
    border-radius: 20px;
    padding: 24px 26px;
    border: 1px solid __BORDER__;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
    animation: fadeSlideUp 0.35s ease-out;
}
.state-safe { border-color: rgba(197, 245, 106, 0.55); }
.state-suspicious { border-color: rgba(245, 158, 11, 0.65); }
.state-phishing { border-color: rgba(239, 68, 68, 0.7); }
.res-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 12px;
}
.res-badge {
    padding: 5px 14px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 800;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.badge-safe { background: rgba(197, 245, 106, 0.16); color: __ACCENT__; border: 1px solid rgba(197, 245, 106, 0.4); }
.badge-suspicious { background: rgba(245, 158, 11, 0.16); color: #FBBF24; border: 1px solid rgba(245, 158, 11, 0.45); }
.badge-phishing { background: rgba(239, 68, 68, 0.18); color: #F87171; border: 1px solid rgba(239, 68, 68, 0.5); }
.res-score { font-size: 1.7rem; font-weight: 900; color: __TEXT__; }
.res-score span { font-size: 0.82rem; font-weight: 500; color: rgba(241, 245, 235, 0.6); }
.res-target {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.82rem;
    color: rgba(241, 245, 235, 0.75);
    background: __BG__;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid __BORDER__;
    word-break: break-all;
    margin-bottom: 14px;
}
.res-summary { font-size: 0.95rem; color: __TEXT__; line-height: 1.55; margin-bottom: 16px; }
.checks-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
@media (max-width: 640px) { .checks-grid { grid-template-columns: 1fr; } }
.check-item {
    background: __BG__;
    border: 1px solid __BORDER__;
    border-radius: 12px;
    padding: 10px 12px;
}
.check-name { font-size: 0.76rem; color: rgba(241, 245, 235, 0.58); font-weight: 600; margin-bottom: 3px; }
.check-val { font-size: 0.87rem; font-weight: 700; color: __TEXT__; }
.signal-pill {
    display: inline-block;
    padding: 4px 10px;
    margin: 3px 6px 3px 0;
    border-radius: 8px;
    font-size: 0.8rem;
    background: __BG__;
    color: __TEXT__;
    border: 1px solid __BORDER__;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: __CARD__ !important;
    color: __ACCENT__ !important;
    border: 1px solid __BORDER__ !important;
    border-radius: 999px !important;
    font-weight: 700 !important;
    padding: 8px 22px !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stButton"] button[kind="secondary"]:hover {
    background: __ACCENT__ !important;
    color: __BG__ !important;
    border-color: __ACCENT__ !important;
}

/* Capabilities Section — Editorial Bento Grid */
.hairline-div {
    max-width: 960px;
    height: 1px;
    margin: 4.5rem auto 0 auto;
    background: linear-gradient(90deg, transparent, __BORDER__, transparent);
}
.section-head {
    text-align: center;
    margin: 3.5rem auto 2.2rem auto;
    max-width: 600px;
}
.section-kicker {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: __ACCENT__;
    margin-bottom: 10px;
}
.section-title {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: __TEXT__;
    margin-bottom: 10px;
}
.section-sub {
    font-size: 0.95rem;
    color: rgba(241, 245, 235, 0.62);
    line-height: 1.55;
}
.cap-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 18px;
    max-width: 960px;
    margin: 0 auto;
}
@media (max-width: 820px) { .cap-grid { grid-template-columns: 1fr; } }
.cap-card {
    position: relative;
    background: linear-gradient(180deg, rgba(23, 29, 18, 0.95) 0%, rgba(15, 19, 12, 0.95) 100%);
    border: 1px solid __BORDER__;
    box-shadow: inset 0 1px 0 rgba(241, 245, 235, 0.05), 0 12px 30px rgba(0, 0, 0, 0.35);
    border-radius: 20px;
    padding: 26px 24px;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.24s ease, box-shadow 0.24s ease;
}
.cap-card:hover {
    transform: translateY(-4px);
    border-color: rgba(197, 245, 106, 0.5);
    box-shadow: inset 0 1px 0 rgba(197, 245, 106, 0.14), 0 18px 40px rgba(0, 0, 0, 0.5);
}
.cap-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 18px;
}
.cap-icon {
    width: 40px;
    height: 40px;
    border-radius: 11px;
    background: rgba(197, 245, 106, 0.08);
    border: 1px solid __BORDER__;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: __ACCENT__;
}
.cap-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: rgba(241, 245, 235, 0.38);
    letter-spacing: 0.06em;
}
.cap-title { font-size: 1.05rem; font-weight: 700; color: __TEXT__; margin-bottom: 8px; letter-spacing: -0.01em; }
.cap-desc { font-size: 0.87rem; color: rgba(241, 245, 235, 0.62); line-height: 1.6; }
.cap-stat {
    margin-top: 18px;
    padding-top: 14px;
    border-top: 1px solid __BORDER__;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 600;
    color: __ACCENT__;
}

/* Info Subpages */
.info-panel {
    max-width: 740px;
    margin: 24px auto;
    background: __CARD__;
    border: 1px solid __BORDER__;
    border-radius: 18px;
    padding: 28px 30px;
    animation: fadeSlideUp 0.35s ease-out;
}
.info-panel h2 { color: __TEXT__; font-size: 1.5rem; font-weight: 800; margin-bottom: 10px; }
.info-panel p, .info-panel li { color: rgba(241, 245, 235, 0.78); font-size: 0.94rem; line-height: 1.65; }
.info-panel code { color: __ACCENT__; background: __BG__; padding: 2px 7px; border-radius: 6px; border: 1px solid __BORDER__; }

/* Premium 4-Column Footer */
.sentinel-footer {
    max-width: 960px;
    margin: 5rem auto 0 auto;
    padding: 40px 24px 20px 24px;
    border-top: 1px solid __BORDER__;
    background: radial-gradient(ellipse 45% 32% at 50% 0%, rgba(197, 245, 106, 0.07) 0%, transparent 75%);
}
.footer-grid {
    display: grid;
    grid-template-columns: 1.6fr 1fr 1fr 1fr;
    gap: 32px;
    margin-bottom: 30px;
}
@media (max-width: 768px) { .footer-grid { grid-template-columns: 1fr 1fr; gap: 24px; } }
@media (max-width: 480px) { .footer-grid { grid-template-columns: 1fr; } }
.footer-brand {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 1rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: __TEXT__;
    margin-bottom: 10px;
}
.footer-brand span { color: __ACCENT__; }
.footer-desc { font-size: 0.84rem; line-height: 1.55; color: rgba(241, 245, 235, 0.6); margin-bottom: 16px; max-width: 260px; }
.footer-socials { display: flex; align-items: center; gap: 10px; }
.social-btn {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: __CARD__;
    border: 1px solid __BORDER__;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: rgba(241, 245, 235, 0.65) !important;
    text-decoration: none !important;
    transition: all 0.2s ease;
}
.social-btn:hover { border-color: __ACCENT__; color: __ACCENT__ !important; transform: translateY(-2px); }
.footer-col-title { font-size: 0.76rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: __TEXT__; margin-bottom: 12px; }
.footer-links { display: flex; flex-direction: column; gap: 8px; }
.footer-link { text-decoration: none !important; font-size: 0.84rem; color: rgba(241, 245, 235, 0.62) !important; transition: color 0.18s ease, transform 0.18s ease; display: inline-block; }
.footer-link:hover { color: __ACCENT__ !important; transform: translateX(3px); }
.footer-bottom {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding-top: 18px;
    border-top: 1px solid __BORDER__;
    font-size: 0.8rem;
    color: rgba(241, 245, 235, 0.45);
}
.back-to-top {
    text-decoration: none !important;
    font-size: 0.78rem;
    font-weight: 600;
    color: __TEXT__ !important;
    background: __CARD__;
    border: 1px solid __BORDER__;
    border-radius: 999px;
    padding: 6px 14px;
    transition: all 0.2s ease;
}
.back-to-top:hover { background: __ACCENT__; color: __BG__ !important; border-color: __ACCENT__; }

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
""".replace("__BG__", BG).replace("__CARD__", CARD).replace("__ACCENT__", ACCENT).replace("__TEXT__", TEXT).replace("__BORDER__", BORDER)

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown(
    '<div class="bg-scene">'
    '<div class="tech-grid"></div>'
    '<div class="ambient-sweep"></div>'
    '<svg class="node-mesh" viewBox="0 0 1440 900" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<line x1="90" y1="140" x2="210" y2="230" stroke="rgba(197,245,106,0.10)" stroke-width="1"/>'
    '<line x1="210" y1="230" x2="130" y2="390" stroke="rgba(197,245,106,0.08)" stroke-width="1"/>'
    '<line x1="130" y1="390" x2="250" y2="520" stroke="rgba(197,245,106,0.08)" stroke-width="1"/>'
    '<line x1="250" y1="520" x2="140" y2="700" stroke="rgba(197,245,106,0.10)" stroke-width="1"/>'
    '<circle class="node-dot" cx="90" cy="140" r="2.8" fill="#C5F56A"/>'
    '<circle class="node-dot" cx="210" cy="230" r="2.2" fill="#C5F56A" style="animation-delay:1.1s"/>'
    '<circle class="node-dot" cx="130" cy="390" r="2.8" fill="#C5F56A" style="animation-delay:2.2s"/>'
    '<circle class="node-dot" cx="250" cy="520" r="2" fill="#C5F56A" style="animation-delay:0.6s"/>'
    '<circle class="node-dot" cx="140" cy="700" r="2.8" fill="#C5F56A" style="animation-delay:1.8s"/>'
    '<line x1="1330" y1="160" x2="1210" y2="270" stroke="rgba(197,245,106,0.10)" stroke-width="1"/>'
    '<line x1="1210" y1="270" x2="1310" y2="430" stroke="rgba(197,245,106,0.08)" stroke-width="1"/>'
    '<line x1="1310" y1="430" x2="1190" y2="590" stroke="rgba(197,245,106,0.08)" stroke-width="1"/>'
    '<line x1="1190" y1="590" x2="1320" y2="740" stroke="rgba(197,245,106,0.10)" stroke-width="1"/>'
    '<circle class="node-dot" cx="1330" cy="160" r="2.8" fill="#C5F56A" style="animation-delay:0.8s"/>'
    '<circle class="node-dot" cx="1210" cy="270" r="2.2" fill="#C5F56A" style="animation-delay:1.9s"/>'
    '<circle class="node-dot" cx="1310" cy="430" r="2.8" fill="#C5F56A" style="animation-delay:2.7s"/>'
    '<circle class="node-dot" cx="1190" cy="590" r="2" fill="#C5F56A" style="animation-delay:0.4s"/>'
    '<circle class="node-dot" cx="1320" cy="740" r="2.8" fill="#C5F56A" style="animation-delay:1.5s"/>'
    '</svg>'
    '<div class="tiny-particle tp-1"></div>'
    '<div class="tiny-particle tp-2"></div>'
    '<div class="tiny-particle tp-3"></div>'
    '<div class="tiny-particle tp-4"></div>'
    '<div class="tiny-particle tp-5"></div>'
    '<div class="tiny-particle tp-6"></div>'
    '</div>',
    unsafe_allow_html=True,
)

SHIELD_LOGO = (
    '<svg width="24" height="24" viewBox="0 0 24 24" fill="none">'
    '<path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" '
    'fill="rgba(197,245,106,0.14)" stroke="#C5F56A" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M9.5 12.2L11.3 14L15 10" stroke="#C5F56A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

LAPTOP_LOCK_SVG = (
    '<div class="hero-svg-float">'
    '<svg width="92" height="92" viewBox="0 0 96 96" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<circle cx="48" cy="48" r="44" stroke="#343F29" stroke-width="1" stroke-dasharray="4 4"/>'
    '<circle cx="48" cy="48" r="34" fill="#171D12" stroke="#343F29" stroke-width="1.2"/>'
    '<path d="M48 20L27 29.5V46C27 59.8 36 72.1 48 76C60 72.1 69 59.8 69 46V29.5L48 20Z" '
    'fill="rgba(197,245,106,0.08)" stroke="#C5F56A" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M40.5 48.5L45.5 53.5L56 42.5" stroke="#C5F56A" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
    '</div>'
)

MODES = {
    "URL Link": {
        "word": "link",
        "subtitle": "Inspect suspicious URLs for phishing, lookalike domains, and obfuscation before you click.",
        "placeholder": "Paste a URL — e.g. https://example.com/offer",
    },
    "Email": {
        "word": "email",
        "subtitle": "Analyze email subjects and body text for credential harvesting and brand impersonation.",
        "placeholder": "Paste suspicious email subject and body...",
    },
    "SMS": {
        "word": "SMS",
        "subtitle": "Detect smishing lures, fake KYC alerts, and malicious shortened links in text messages.",
        "placeholder": "Paste a suspicious SMS message...",
    },
    "HTML": {
        "word": "page",
        "subtitle": "Inspect raw webpage HTML or login form snippets for credential-stealing patterns.",
        "placeholder": "Paste HTML snippet or login form code...",
    },
}

SCAN_STAGES = [
    "URL & protocol structure parsing",
    "Host, IP & shortener inspection",
    "Shannon entropy & obfuscation check",
    "Suspicious keyword detection",
    "Neural network phishing classification",
]


@st.cache_resource(show_spinner=False)
def get_model():
    return load_detector()


def render_scanner_html(target_preview: str, active_idx: int) -> str:
    safe_target = html.escape(target_preview[:140] + ("..." if len(target_preview) > 140 else ""))
    rows = []
    for i, label in enumerate(SCAN_STAGES):
        if i < active_idx:
            cls, icon = "stage-done", "✓"
        elif i == active_idx:
            cls, icon = "stage-active", "◉"
        else:
            cls, icon = "stage-wait", "○"
        rows.append(f'<div class="stage-row {cls}"><span>{icon}</span><span>{label}</span></div>')
    return (
        '<div class="scanner-card">'
        '<div class="scan-beam"></div>'
        '<div class="scanner-header">'
        '<div class="spinner-ring"></div>'
        '<div>'
        '<div class="scanner-title">SENTINEL AI Analysis in Progress...</div>'
        f'<div class="scanner-target">{safe_target}</div>'
        '</div>'
        '</div>'
        f'<div class="stage-list">{"".join(rows)}</div>'
        '</div>'
    )


def build_backend_checks(feats: dict) -> list[tuple[str, str]]:
    proto = "Explicit HTTPS" if feats["is_https"] else "Unencrypted HTTP"
    ip_val = "🚨 Raw IPv4 Host Detected" if feats["has_ip"] else "✅ Standard Domain Host"
    short_val = "⚠️ URL Shortener Domain" if feats["is_shortener"] else "✅ Direct Destination"
    kw_hits = feats["keyword_hits"]
    kw_val = f"🚨 {kw_hits} Phishing Keywords" if kw_hits >= 2 else (f"⚠️ {kw_hits} Keyword Hit" if kw_hits == 1 else "✅ 0 Suspicious Keywords")
    ent = feats["domain_entropy"]
    ent_val = f"⚠️ High ({ent})" if ent >= 3.8 else f"✅ Normal ({ent})"
    struct_val = f"{feats['subdomain_count']} subdomains • {feats['count_hyphens']} hyphens • {feats['url_length']} chars"
    return [
        ("Protocol Check (Lexical)", proto),
        ("Host IP Inspection", ip_val),
        ("URL Shortener Check", short_val),
        ("Suspicious Keyword Scan", kw_val),
        ("Domain Entropy", ent_val),
        ("URL Structure", struct_val),
    ]


def build_summary(tier: str, prob: float, feats: dict) -> str:
    if tier == "PHISHING":
        return (
            f"Our PyTorch neural network flagged this input as <strong>PHISHING</strong> with a "
            f"<strong>{prob:.2f}%</strong> phishing probability based on its character n-gram and structural patterns "
            f"({feats['keyword_hits']} keyword hits, domain entropy {feats['domain_entropy']})."
        )
    if tier == "SUSPICIOUS":
        return (
            f"This input falls in the <strong>SUSPICIOUS</strong> zone (<strong>{prob:.2f}%</strong> phishing risk). "
            f"Verify the exact domain spelling and avoid entering credentials unless you trust the source."
        )
    return (
        f"Our PyTorch neural network classified this input as <strong>SAFE</strong> "
        f"(only <strong>{prob:.2f}%</strong> phishing risk) with no high-risk lexical or obfuscation signals."
    )


if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "input_key" not in st.session_state:
    st.session_state.input_key = 0

current_page = st.query_params.get("page", "home")
if current_page not in ("home", "intel", "how", "docs", "api"):
    current_page = "home"

st.markdown('<div id="top"></div>', unsafe_allow_html=True)

# --- Floating Glassmorphism Navbar ---
NAV_ITEMS = [
    ("home", "Scanner"),
    ("intel", "Threat Intelligence"),
    ("how", "How It Works"),
    ("docs", "Documentation"),
]
desktop_links = "".join(
    f'<a href="?page={slug}" target="_self" class="nav-link {"active" if current_page == slug else ""}">{label}</a>'
    for slug, label in NAV_ITEMS
)
mobile_links = desktop_links + '<a href="?page=api" target="_self" class="nav-link">API Access</a>'

st.markdown(
    '<div class="sentinel-nav-wrap">'
    '<input type="checkbox" id="nav-toggle"/>'
    '<nav class="sentinel-nav">'
    f'<a href="?page=home" target="_self" class="nav-brand">{SHIELD_LOGO}<span>SENTINEL</span>&nbsp;AI</a>'
    f'<div class="nav-links">{desktop_links}</div>'
    '<div class="nav-actions">'
    '<a href="?page=api" target="_self" class="nav-cta">API Access</a>'
    '<label for="nav-toggle" class="nav-burger" aria-label="Menu"><span></span><span></span><span></span></label>'
    '</div>'
    '</nav>'
    f'<div class="nav-mobile-drawer">{mobile_links}</div>'
    '</div>',
    unsafe_allow_html=True,
)

if current_page == "home":
    selected_mode = st.pills(
        "Mode",
        options=list(MODES.keys()),
        default="URL Link",
        selection_mode="single",
        label_visibility="collapsed",
    )
    if not selected_mode:
        selected_mode = "URL Link"
    cfg = MODES[selected_mode]

    st.markdown(
        f'<div class="hero-wrap">'
        f'<div class="hero-eyebrow"><span class="eyebrow-dot"></span>PyTorch Neural Engine &bull; 95.56% Val Accuracy</div>'
        f'{LAPTOP_LOCK_SVG}'
        f'<div class="hero-headline">Is this <span>{cfg["word"]}</span> safe?</div>'
        f'<div class="hero-subtitle">{cfg["subtitle"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.form("scan_form", clear_on_submit=False):
        c_in, c_btn = st.columns([10, 1.2])
        user_text = c_in.text_input(
            "Scan input",
            key=f"scan_input_{st.session_state.input_key}",
            placeholder=cfg["placeholder"],
            label_visibility="collapsed",
        )
        submitted = c_btn.form_submit_button("→", type="primary")

    st.markdown(
        '<div class="trust-row">'
        '<span class="trust-dot">'
        '<svg width="10" height="10" viewBox="0 0 24 24" fill="none">'
        '<path d="M5 13L9.5 17.5L19 7" stroke="#0B0D09" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
        '</span>'
        '<span>Local neural inference &bull; Zero data stored</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    scan_slot = st.empty()

    if submitted:
        target = user_text.strip()
        if not target:
            st.warning("Please paste a URL or message to scan.")
        else:
            bundle = get_model()
            res = None
            for idx in range(len(SCAN_STAGES)):
                scan_slot.markdown(render_scanner_html(target, idx), unsafe_allow_html=True)
                if idx == len(SCAN_STAGES) - 1:
                    res = inspect_url(target, bundle)
                time.sleep(0.28)
            st.session_state.last_result = res
            scan_slot.empty()

    if st.session_state.last_result is not None:
        res = st.session_state.last_result
        prob = res["phishing_probability"]
        conf = res["confidence"]
        feats = res["extracted_features"]

        if prob >= 60:
            tier, card_cls, badge_cls, icon = "PHISHING", "state-phishing", "badge-phishing", "🚨"
        elif prob >= 35:
            tier, card_cls, badge_cls, icon = "SUSPICIOUS", "state-suspicious", "badge-suspicious", "⚠️"
        else:
            tier, card_cls, badge_cls, icon = "SAFE", "state-safe", "badge-safe", "✅"

        checks = build_backend_checks(feats)
        checks_html = "".join(
            f'<div class="check-item"><div class="check-name">{html.escape(k)}</div>'
            f'<div class="check-val">{html.escape(v)}</div></div>'
            for k, v in checks
        )
        safe_url = html.escape(res["url"][:180] + ("..." if len(res["url"]) > 180 else ""))
        summary_html = build_summary(tier, prob, feats)

        scan_slot.markdown(
            f'<div class="result-card {card_cls}">'
            f'<div class="res-top">'
            f'<span class="res-badge {badge_cls}">{icon} {tier}</span>'
            f'<div class="res-score">{conf:.2f}% <span>Model Confidence</span></div>'
            f'</div>'
            f'<div class="res-target">{safe_url}</div>'
            f'<div class="res-summary">{summary_html}</div>'
            f'<div class="checks-grid">{checks_html}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        _, mid_col, _ = st.columns([1.15, 4.7, 1.15])
        with mid_col:
            with st.expander("Technical Details & Extracted Features"):
                st.caption(
                    f"Backend: PyTorch PhishingNeuralNet (Char-CNN + N-Gram MLP) | "
                    f"Malicious Probability: {prob:.2f}% | Verdict Confidence: {conf:.2f}%"
                )
                pills = "".join(
                    f'<span class="signal-pill"><b>{k}:</b> {v}</span>'
                    for k, v in feats.items()
                )
                st.markdown(pills, unsafe_allow_html=True)

            if st.button("🔄 Scan another URL", type="secondary"):
                st.session_state.last_result = None
                st.session_state.input_key += 1
                st.rerun()

    # --- Cohesive Capabilities Section ---
    ICON_NET = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8.2 7.2L15.8 7.2M7.3 8.1L10.8 15.8M16.7 8.1L13.2 15.8"/></svg>'
    ICON_LEX = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 7h16M4 12h10M4 17h13"/><circle cx="18" cy="15" r="3"/></svg>'
    ICON_SHIELD = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3L5 6v6c0 5 3.5 8.5 7 9.5 3.5-1 7-4.5 7-9.5V6l-7-3z"/><path d="M9.5 12.2l1.8 1.8 3.7-4"/></svg>'

    st.markdown(
        '<div class="hairline-div"></div>'
        '<div class="section-head">'
        '<div class="section-kicker">Architecture</div>'
        '<div class="section-title">Multi-vector neural threat inspection</div>'
        '<div class="section-sub">Engineered on a 1.23M-parameter PyTorch hybrid network trained across real-world URLs, emails, SMS, and HTML payloads.</div>'
        '</div>'
        '<div class="cap-grid">'
        '<div class="cap-card">'
        f'<div class="cap-top"><div class="cap-icon">{ICON_NET}</div><span class="cap-num">01</span></div>'
        '<div class="cap-title">Hybrid Char-CNN + MLP</div>'
        '<div class="cap-desc">Multi-scale 1D convolutions and 4,096-dim character n-grams detect typosquatting and zero-day phishing patterns.</div>'
        '<div class="cap-stat">0.9860 ROC-AUC</div>'
        '</div>'
        '<div class="cap-card">'
        f'<div class="cap-top"><div class="cap-icon">{ICON_LEX}</div><span class="cap-num">02</span></div>'
        '<div class="cap-title">Lexical &amp; Entropy Engine</div>'
        '<div class="cap-desc">Extracts 19 structural signals including Shannon domain entropy, IPv4 hosts, shorteners, and suspicious keywords.</div>'
        '<div class="cap-stat">19 Structural Signals</div>'
        '</div>'
        '<div class="cap-card">'
        f'<div class="cap-top"><div class="cap-icon">{ICON_SHIELD}</div><span class="cap-num">03</span></div>'
        '<div class="cap-title">4-Vector Coverage</div>'
        '<div class="cap-desc">Trained on 77,438 deduplicated samples spanning phishing URLs, smishing SMS, corporate emails, and HTML forms.</div>'
        '<div class="cap-stat">95.56% Validation Accuracy</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

elif current_page == "intel":
    st.markdown(
        '<div class="info-panel">'
        '<h2>Threat Intelligence &amp; Model Telemetry</h2>'
        '<p>SENTINEL AI runs <code>PhishingNeuralNet</code> trained for 100 epochs on <code>combined_reduced.json</code> '
        '(77,438 unique deduplicated URLs, SMS, emails, and HTML samples).</p>'
        '<ul>'
        '<li><strong>Validation Accuracy:</strong> 95.56% (15,488 held-out samples)</li>'
        '<li><strong>Precision / Recall:</strong> 95.28% / 94.08%</li>'
        '<li><strong>F1-Score / ROC-AUC:</strong> 0.9467 / 0.9860</li>'
        '<li><strong>Parameters:</strong> 1,231,233 trainable weights (<code>models/phishing_detector_nn.pt</code>)</li>'
        '</ul>'
        '</div>',
        unsafe_allow_html=True,
    )

elif current_page == "how":
    st.markdown(
        '<div class="info-panel">'
        '<h2>How SENTINEL AI Works</h2>'
        '<ul>'
        '<li><strong>1. Lexical Inspection:</strong> <code>src/feature_extractor.py</code> extracts protocol prefix, IPv4 hosts, URL shorteners, subdomains, Shannon entropy, and suspicious keywords.</li>'
        '<li><strong>2. Dual-Branch Neural Network:</strong> Character sequences (512 chars) pass through parallel 1D convolutions (kernels 3, 5, 7) while 3–5 character n-grams pass through a dense MLP.</li>'
        '<li><strong>3. Risk Classification:</strong> Outputs exact phishing probability and maps to <code>SAFE</code> (&lt;35%), <code>SUSPICIOUS</code> (35%–59.9%), or <code>PHISHING</code> (&ge;60%).</li>'
        '</ul>'
        '</div>',
        unsafe_allow_html=True,
    )

elif current_page == "docs":
    st.markdown(
        '<div class="info-panel">'
        '<h2>Documentation &amp; CLI</h2>'
        '<ul>'
        '<li><strong>Launch Web App:</strong> <code>.\\.venv\\Scripts\\python.exe -m streamlit run app.py</code></li>'
        '<li><strong>CLI Inspection:</strong> <code>.\\.venv\\Scripts\\python.exe src\\predict.py "https://example.com"</code></li>'
        '<li><strong>Train 100-Epoch Neural Net:</strong> <code>.\\.venv\\Scripts\\python.exe -u src\\train_nn.py</code></li>'
        '</ul>'
        '</div>',
        unsafe_allow_html=True,
    )

elif current_page == "api":
    st.markdown(
        '<div class="info-panel">'
        '<h2>Python Inference API</h2>'
        '<p>Call <code>inspect_url</code> from <code>src/predict.py</code> directly in your Python services:</p>'
        '<p><code>from src.predict import load_detector, inspect_url<br/>'
        'bundle = load_detector()<br/>'
        'result = inspect_url("https://example.com", bundle)</code></p>'
        '<p>Returns <code>prediction</code>, <code>label</code>, <code>confidence</code>, <code>phishing_probability</code>, and <code>extracted_features</code>.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

# --- Minimal 4-Column Footer ---
GH_ICON = '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.58 2 12.26c0 4.53 2.87 8.37 6.84 9.73.5.09.68-.22.68-.49 0-.24-.01-.88-.01-1.73-2.78.62-3.37-1.37-3.37-1.37-.45-1.18-1.11-1.5-1.11-1.5-.91-.64.07-.63.07-.63 1 .07 1.53 1.06 1.53 1.06.89 1.57 2.34 1.12 2.91.85.09-.66.35-1.12.63-1.38-2.22-.26-4.55-1.14-4.55-5.08 0-1.12.39-2.04 1.03-2.76-.1-.26-.45-1.31.1-2.73 0 0 .84-.28 2.75 1.05A9.38 9.38 0 0 1 12 6.84c.85 0 1.71.12 2.51.35 1.91-1.33 2.75-1.05 2.75-1.05.55 1.42.2 2.47.1 2.73.64.72 1.03 1.64 1.03 2.76 0 3.95-2.34 4.82-4.57 5.07.36.32.68.94.68 1.9 0 1.37-.01 2.48-.01 2.82 0 .27.18.59.69.49A10.03 10.03 0 0 0 22 12.26C22 6.58 17.52 2 12 2Z"/></svg>'
X_ICON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2H21.5l-7.11 8.13L22.75 22h-6.55l-5.13-6.71L5.2 22H1.94l7.6-8.69L1.5 2h6.72l4.64 6.13L18.244 2Zm-1.15 18h1.8L7.23 3.9H5.3L17.094 20Z"/></svg>'
LI_ICON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M6.94 8.5H3.56V19.5H6.94V8.5ZM5.25 3.5A1.97 1.97 0 1 0 5.28 7.44 1.97 1.97 0 0 0 5.25 3.5ZM20.44 13.02c0-3.03-1.62-4.44-3.78-4.44-1.74 0-2.52.96-2.96 1.63V8.5H10.33c.04.96 0 11 0 11h3.37v-6.14c0-.33.02-.66.12-.9.26-.66.86-1.34 1.86-1.34 1.31 0 1.84 1 1.84 2.47V19.5h3.37v-6.48Z"/></svg>'

st.markdown(
    '<footer class="sentinel-footer">'
    '<div class="footer-grid">'
    '<div>'
    f'<div class="footer-brand">{SHIELD_LOGO}<span>SENTINEL</span>&nbsp;AI</div>'
    '<div class="footer-desc">AI-powered phishing &amp; scam detection platform analyzing URLs, emails, SMS, and HTML in real time.</div>'
    '<div class="footer-socials">'
    f'<a href="#top" target="_self" class="social-btn" aria-label="GitHub">{GH_ICON}</a>'
    f'<a href="#top" target="_self" class="social-btn" aria-label="X">{X_ICON}</a>'
    f'<a href="#top" target="_self" class="social-btn" aria-label="LinkedIn">{LI_ICON}</a>'
    '</div>'
    '</div>'
    '<div>'
    '<div class="footer-col-title">Platform</div>'
    '<div class="footer-links">'
    '<a href="?page=home" target="_self" class="footer-link">URL Scanner</a>'
    '<a href="?page=home" target="_self" class="footer-link">Email Security</a>'
    '<a href="?page=home" target="_self" class="footer-link">SMS Protection</a>'
    '<a href="?page=home" target="_self" class="footer-link">HTML Inspection</a>'
    '</div>'
    '</div>'
    '<div>'
    '<div class="footer-col-title">Resources</div>'
    '<div class="footer-links">'
    '<a href="?page=docs" target="_self" class="footer-link">Documentation</a>'
    '<a href="?page=how" target="_self" class="footer-link">How It Works</a>'
    '<a href="?page=intel" target="_self" class="footer-link">Threat Analytics</a>'
    '<a href="?page=api" target="_self" class="footer-link">API Access</a>'
    '</div>'
    '</div>'
    '<div>'
    '<div class="footer-col-title">Legal</div>'
    '<div class="footer-links">'
    '<a href="#top" target="_self" class="footer-link">Privacy Policy</a>'
    '<a href="#top" target="_self" class="footer-link">Terms of Service</a>'
    '<a href="#top" target="_self" class="footer-link">Contact</a>'
    '</div>'
    '</div>'
    '</div>'
    '<div class="footer-bottom">'
    '<span>© 2026 SENTINEL AI. All rights reserved.</span>'
    '<a href="#top" target="_self" class="back-to-top">↑ Back to top</a>'
    '</div>'
    '</footer>',
    unsafe_allow_html=True,
)
