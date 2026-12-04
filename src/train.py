import os
import re
import sys
import json
import time
import joblib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from concurrent.futures import ProcessPoolExecutor
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, roc_curve
)
from xgboost import XGBClassifier

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from feature_extractor import extract_url_features

FEATURE_NAMES = [
    "url_length", "domain_length", "path_length", "count_dots",
    "count_hyphens", "count_underscores", "count_slashes", "count_questions",
    "count_equals", "count_at", "count_ampersand", "digit_ratio",
    "has_ip", "domain_entropy", "url_entropy", "subdomain_count",
    "keyword_hits", "is_shortener"
]


def _extract_batch(urls):
    rows = []
    for u in urls:
        f = extract_url_features(u)
        rows.append([f[k] for k in FEATURE_NAMES])
    return np.asarray(rows, dtype=np.float32)


def load_or_extract_features(json_path: str, cache_path: str):
    if os.path.exists(cache_path):
        print(f"    Loading cached feature matrix from: {cache_path}")
        cached = np.load(cache_path)
        return cached["X"], cached["y"]

    print(f"    Reading raw JSON dataset: {json_path}")
    with open(json_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    print(f"    Raw records loaded: {len(raw_data):,}")

    # Deduplicate by scheme-stripped URL to prevent train/test leakage
    seen = {}
    for item in raw_data:
        raw_url = str(item["text"]).strip()
        norm_url = re.sub(r'^https?://', '', raw_url, flags=re.IGNORECASE)
        if norm_url and norm_url not in seen:
            seen[norm_url] = int(item["label"])

    urls = list(seen.keys())
    y = np.asarray(list(seen.values()), dtype=np.int32)
    print(f"    Unique normalized URLs: {len(urls):,} "
          f"(Benign={int((y == 0).sum()):,}, Phishing={int((y == 1).sum()):,})")

    t0 = time.time()
    n_workers = max(1, (os.cpu_count() or 4) - 1)
    chunk_size = max(1, len(urls) // n_workers + 1)
    chunks = [urls[i:i + chunk_size] for i in range(0, len(urls), chunk_size)]

    print(f"    Extracting {len(FEATURE_NAMES)} lexical features across {n_workers} CPU workers...")
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        parts = list(ex.map(_extract_batch, chunks))
    X = np.vstack(parts)
    print(f"    Feature extraction completed in {time.time() - t0:.2f}s")

    np.savez_compressed(cache_path, X=X, y=y)
    print(f"    Cached feature matrix to: {cache_path}")
    return X, y


def run_training_pipeline():
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    json_path = os.path.join(project_dir, "data", "phishing-dataset", "urls.json")
    cache_path = os.path.join(project_dir, "data", "urls_features_cache.npz")
    models_dir = os.path.join(project_dir, "models")
    results_dir = os.path.join(project_dir, "results")

    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)

    print("=" * 68)
    print("   MALICIOUS URL DETECTOR - GPU TRAINING PIPELINE (XGBOOST CUDA)   ")
    print("=" * 68)

    # 1. Load & Prepare Features
    print("\n[1] Loading & Preprocessing Dataset...")
    X, y = load_or_extract_features(json_path, cache_path)
    print(f"    Dataset shape: {X.shape} | Benign: {int((y == 0).sum()):,} | Phishing: {int((y == 1).sum()):,}")

    # 2. Stratified 80/20 Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"\n[2] Stratified 80/20 Split:")
    print(f"    Training samples : {len(X_train):,}")
    print(f"    Test samples     : {len(X_test):,}")

    # 3. Baseline Logistic Regression
    print("\n[3] Training Baseline Model: Logistic Regression (CPU)...")
    t_base = time.time()
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    baseline_model = LogisticRegression(max_iter=500, random_state=42)
    baseline_model.fit(X_train_scaled, y_train)
    y_pred_base = baseline_model.predict(X_test_scaled)
    y_prob_base = baseline_model.predict_proba(X_test_scaled)[:, 1]

    acc_base = accuracy_score(y_test, y_pred_base)
    f1_base = f1_score(y_test, y_pred_base)
    roc_base = roc_auc_score(y_test, y_prob_base)
    print(f"    Baseline done in {time.time() - t_base:.2f}s | "
          f"Accuracy: {acc_base * 100:.2f}% | F1: {f1_base:.4f} | ROC-AUC: {roc_base:.4f}")

    # 4. Option 1: XGBoost Classifier on GPU (100 Epochs / Boosting Rounds)
    print("\n[4] Training XGBoost Classifier on GPU (device='cuda', 100 epochs)...")
    xgb_params = dict(
        n_estimators=100,
        max_depth=8,
        learning_rate=0.1,
        subsample=0.85,
        colsample_bytree=0.85,
        tree_method="hist",
        device="cuda",
        eval_metric=["logloss", "error", "auc"],
        random_state=42,
    )

    t_gpu = time.time()
    xgb_model = XGBClassifier(**xgb_params)
    xgb_model.fit(
        X_train, y_train,
        eval_set=[(X_train, y_train), (X_test, y_test)],
        verbose=5
    )
    gpu_train_time = time.time() - t_gpu
    print(f"    GPU 100-epoch training completed in {gpu_train_time:.2f}s")

    # 5-Fold Stratified CV on Training Set (GPU)
    print("\n[5] Running 5-Fold Stratified Cross-Validation on GPU...")
    t_cv = time.time()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_model = XGBClassifier(
        n_estimators=100, max_depth=8, learning_rate=0.1,
        subsample=0.85, colsample_bytree=0.85,
        tree_method="hist", device="cuda", eval_metric="logloss", random_state=42
    )
    cv_scores = cross_val_score(cv_model, X_train, y_train, cv=cv, scoring="f1")
    print(f"    5-Fold CV F1-Scores: {[round(float(s), 4) for s in cv_scores]}")
    print(f"    Mean CV F1-Score   : {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f}) "
          f"[took {time.time() - t_cv:.2f}s]")

    # 6. Evaluate on Unseen Test Set
    print("\n[6] Evaluating Final GPU XGBoost Model on Unseen Test Data...")
    y_pred_xgb = xgb_model.predict(X_test)
    y_prob_xgb = xgb_model.predict_proba(X_test)[:, 1]

    acc_xgb = accuracy_score(y_test, y_pred_xgb)
    prec_xgb = precision_score(y_test, y_pred_xgb)
    rec_xgb = recall_score(y_test, y_pred_xgb)
    f1_xgb = f1_score(y_test, y_pred_xgb)
    roc_xgb = roc_auc_score(y_test, y_prob_xgb)
    cm_xgb = confusion_matrix(y_test, y_pred_xgb)

    print("    --------------------------------------------------")
    print(f"    Accuracy  : {acc_xgb * 100:.2f}%")
    print(f"    Precision : {prec_xgb * 100:.2f}%")
    print(f"    Recall    : {rec_xgb * 100:.2f}%")
    print(f"    F1-Score  : {f1_xgb:.4f}")
    print(f"    ROC-AUC   : {roc_xgb:.4f}")
    print(f"    Confusion Matrix:\n{cm_xgb}")
    print("    --------------------------------------------------")

    # 7. Feature Importance Analysis
    importances = xgb_model.feature_importances_
    sorted_idx = np.argsort(importances)[::-1]
    print("\n[7] Top 8 Most Discriminative URL Features:")
    top_features = []
    for rank, idx in enumerate(sorted_idx[:8], 1):
        feat_name = FEATURE_NAMES[idx]
        feat_imp = float(importances[idx])
        top_features.append({"feature": feat_name, "importance": round(feat_imp, 4)})
        print(f"    {rank}. {feat_name:<20}: {feat_imp * 100:.2f}%")

    # 8. Visual Evaluation Plots
    plt.figure(figsize=(14, 5))

    plt.subplot(1, 3, 1)
    plt.imshow(cm_xgb, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title('Confusion Matrix (Unseen Test Set)', fontsize=12, fontweight='bold')
    plt.colorbar()
    tick_marks = np.arange(2)
    plt.xticks(tick_marks, ['Benign', 'Malicious'])
    plt.yticks(tick_marks, ['Benign', 'Malicious'])
    thresh = cm_xgb.max() / 2.0
    for i in range(cm_xgb.shape[0]):
        for j in range(cm_xgb.shape[1]):
            plt.text(j, i, format(cm_xgb[i, j], ',d'),
                     ha="center", va="center",
                     color="white" if cm_xgb[i, j] > thresh else "black",
                     fontsize=12, fontweight='bold')
    plt.ylabel('True Ground Truth')
    plt.xlabel('Predicted Label')

    plt.subplot(1, 3, 2)
    fpr_base, tpr_base, _ = roc_curve(y_test, y_prob_base)
    fpr_xgb, tpr_xgb, _ = roc_curve(y_test, y_prob_xgb)
    plt.plot(fpr_base, tpr_base, label=f'Logistic Regression (AUC={roc_base:.3f})', linestyle='--')
    plt.plot(fpr_xgb, tpr_xgb, label=f'XGBoost GPU (AUC={roc_xgb:.3f})', color='darkgreen', linewidth=2)
    plt.plot([0, 1], [0, 1], 'k--', alpha=0.5)
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curve Comparison', fontsize=12, fontweight='bold')
    plt.legend(loc='lower right', fontsize=9)
    plt.grid(alpha=0.3)

    plt.subplot(1, 3, 3)
    top_indices = sorted_idx[:8][::-1]
    plt.barh([FEATURE_NAMES[i] for i in top_indices], [importances[i] for i in top_indices], color='teal')
    plt.title('Top 8 Feature Importances', fontsize=12, fontweight='bold')
    plt.xlabel('Gain Importance')
    plt.grid(axis='x', alpha=0.3)

    plt.tight_layout()
    plots_path = os.path.join(results_dir, "model_performance_visuals.png")
    plt.savefig(plots_path, dpi=200)
    plt.close()
    print(f"\n[8] Performance visuals saved to: {plots_path}")

    # 9. Save Trained Model Bundle
    model_artifact = {
        "model": xgb_model,
        "feature_names": FEATURE_NAMES,
        "metrics": {
            "accuracy": round(float(acc_xgb), 4),
            "precision": round(float(prec_xgb), 4),
            "recall": round(float(rec_xgb), 4),
            "f1_score": round(float(f1_xgb), 4),
            "roc_auc": round(float(roc_xgb), 4),
            "cv_mean_f1": round(float(cv_scores.mean()), 4),
            "gpu_train_seconds": round(float(gpu_train_time), 2),
            "n_estimators": 100
        },
        "top_features": top_features
    }
    model_save_path = os.path.join(models_dir, "phishing_detector_xgb.joblib")
    joblib.dump(model_artifact, model_save_path)
    print(f"[9] Serialized model bundle exported to: {model_save_path}")

    # 10. Write Evaluation Report
    eval_md_path = os.path.join(results_dir, "evaluation_metrics.md")
    with open(eval_md_path, "w", encoding="utf-8") as f:
        f.write("# Model Training & Evaluation Report\n\n")
        f.write("- **Task:** Real-World Phishing & Malicious URL Classification\n")
        f.write(f"- **Dataset Size:** {len(X):,} unique normalized URLs (`data/phishing-dataset/urls.json`)\n")
        f.write("- **Train/Test Split:** 80% / 20% Stratified\n")
        f.write(f"- **GPU Training Time (100 epochs):** {gpu_train_time:.2f}s (XGBoost CUDA)\n\n")
        f.write("## 1. Comparative Performance\n\n")
        f.write("| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- | :--- |\n")
        f.write(f"| **Logistic Regression (Baseline)** | {acc_base*100:.2f}% | {precision_score(y_test, y_pred_base)*100:.2f}% | {recall_score(y_test, y_pred_base)*100:.2f}% | {f1_base:.4f} | {roc_base:.4f} |\n")
        f.write(f"| **XGBoost Classifier (GPU, 100 epochs)** | **{acc_xgb*100:.2f}%** | **{prec_xgb*100:.2f}%** | **{rec_xgb*100:.2f}%** | **{f1_xgb:.4f}** | **{roc_xgb:.4f}** |\n\n")
        f.write("## 2. Confusion Matrix (XGBoost GPU)\n\n")
        f.write(f"- True Negatives (Correctly Identified Benign): **{cm_xgb[0,0]:,}**\n")
        f.write(f"- False Positives (Benign misclassified as Malicious): **{cm_xgb[0,1]:,}**\n")
        f.write(f"- False Negatives (Malicious missed): **{cm_xgb[1,0]:,}**\n")
        f.write(f"- True Positives (Correctly Flagged Attacks): **{cm_xgb[1,1]:,}**\n\n")
        f.write("## 3. Top Feature Importances\n\n")
        for tf in top_features:
            f.write(f"- `{tf['feature']}`: {tf['importance']*100:.2f}%\n")
    print(f"[10] Evaluation markdown report generated at: {eval_md_path}")
    print("\n[+] GPU Training Pipeline Completed Successfully!")


if __name__ == "__main__":
    run_training_pipeline()
