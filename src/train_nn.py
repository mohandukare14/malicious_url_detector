import os
import json
import time
import numpy as np
import torch
import torch.nn as nn
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix
)

MAX_CHAR_LEN = 512
N_HASH_FEATURES = 4096
EPOCHS = 100
BATCH_SIZE = 1024


def encode_chars(texts, max_len=MAX_CHAR_LEN):
    arr = np.zeros((len(texts), max_len), dtype=np.uint8)
    for i, t in enumerate(texts):
        b = t[:max_len].encode("ascii", errors="ignore")
        if b:
            arr[i, :len(b)] = np.frombuffer(b, dtype=np.uint8) % 128
    return arr


class PhishingNeuralNet(nn.Module):
    """Hybrid Char-CNN + N-Gram MLP with real matrix weights (W*x + b)."""
    def __init__(self, vocab_size=128, embed_dim=48, n_hash=N_HASH_FEATURES):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.convs = nn.ModuleList([
            nn.Conv1d(embed_dim, 128, kernel_size=k, padding=k // 2)
            for k in (3, 5, 7)
        ])
        self.conv_bn = nn.BatchNorm1d(384)

        self.ngram_fc = nn.Sequential(
            nn.Linear(n_hash, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.3),
        )

        self.classifier = nn.Sequential(
            nn.Linear(384 + 256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 1),
        )

    def forward(self, char_ids, ngram_vec):
        x = self.embedding(char_ids.long()).transpose(1, 2)
        conv_outs = [torch.relu(conv(x)).amax(dim=2) for conv in self.convs]
        char_feat = torch.relu(self.conv_bn(torch.cat(conv_outs, dim=1)))
        ngram_feat = self.ngram_fc(ngram_vec.float())
        fused = torch.cat([char_feat, ngram_feat], dim=1)
        return self.classifier(fused).squeeze(1)


def evaluate(model, X_char, X_ngram, y_true_np, device, batch_size=2048):
    model.eval()
    all_probs = []
    n = len(y_true_np)
    with torch.no_grad():
        for start in range(0, n, batch_size):
            end = min(start + batch_size, n)
            ch = X_char[start:end]
            ng = X_ngram[start:end]
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(ch, ng)
                probs = torch.sigmoid(logits)
            all_probs.append(probs.cpu().numpy())
    y_prob = np.concatenate(all_probs)
    y_pred = (y_prob >= 0.5).astype(np.int32)
    return {
        "y_true": y_true_np,
        "y_pred": y_pred,
        "y_prob": y_prob,
        "acc": accuracy_score(y_true_np, y_pred),
        "prec": precision_score(y_true_np, y_pred, zero_division=0),
        "rec": recall_score(y_true_np, y_pred, zero_division=0),
        "f1": f1_score(y_true_np, y_pred, zero_division=0),
        "auc": roc_auc_score(y_true_np, y_prob),
        "cm": confusion_matrix(y_true_np, y_pred),
    }


def main():
    torch.manual_seed(42)
    np.random.seed(42)

    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(project_dir, "data", "phishing-dataset", "combined_reduced.json")
    models_dir = os.path.join(project_dir, "models")
    results_dir = os.path.join(project_dir, "results")
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)

    log_path = os.path.join(results_dir, "training_nn.log")
    log_file = open(log_path, "w", encoding="utf-8")

    def log(msg=""):
        print(msg, flush=True)
        log_file.write(msg + "\n")
        log_file.flush()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    log("=" * 72)
    log("  PYTORCH NEURAL NETWORK TRAINING (100 EPOCHS ON CUDA)  ")
    log("=" * 72)
    log(f"Device   : {device}" + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else ""))
    log(f"Log file : {log_path}")

    # 1. Load & Deduplicate combined_reduced.json
    log(f"\n[1] Loading {data_path}...")
    with open(data_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    seen = {}
    for item in raw:
        t = str(item["text"]).strip()
        if t and t not in seen:
            seen[t] = int(item["label"])
    texts = list(seen.keys())
    labels = np.asarray(list(seen.values()), dtype=np.int32)
    log(f"    Raw: {len(raw):,} | Unique: {len(texts):,} "
        f"(Benign={int((labels == 0).sum()):,}, Phishing={int((labels == 1).sum()):,})")

    # 2. Split & Vectorize
    idx_all = np.arange(len(texts))
    idx_tr, idx_va = train_test_split(idx_all, test_size=0.20, random_state=42, stratify=labels)
    tr_texts = [texts[i] for i in idx_tr]
    va_texts = [texts[i] for i in idx_va]
    y_tr_np, y_va_np = labels[idx_tr], labels[idx_va]
    log(f"\n[2] Stratified 80/20 Split: Train={len(tr_texts):,} | Val/Test={len(va_texts):,}")

    t0 = time.time()
    vectorizer = HashingVectorizer(
        analyzer="char_wb", ngram_range=(3, 5),
        n_features=N_HASH_FEATURES, norm="l2", dtype=np.float32
    )
    X_tr_ngram = torch.from_numpy(vectorizer.transform([t[:2048] for t in tr_texts]).toarray().astype(np.float16)).to(device)
    X_va_ngram = torch.from_numpy(vectorizer.transform([t[:2048] for t in va_texts]).toarray().astype(np.float16)).to(device)
    X_tr_char = torch.from_numpy(encode_chars(tr_texts)).to(device)
    X_va_char = torch.from_numpy(encode_chars(va_texts)).to(device)
    y_tr = torch.from_numpy(y_tr_np.astype(np.float32)).to(device)
    log(f"    Encoded & staged tensors on {device} in {time.time() - t0:.2f}s")

    # 3. Build Model
    model = PhishingNeuralNet().to(device)
    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    log(f"\n[3] Model Architecture: PhishingNeuralNet ({n_params:,} trainable parameters)")

    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    # 4. 100-Epoch Training Loop
    log(f"\n[4] Training for {EPOCHS} epochs on {device}...")
    best_f1 = -1.0
    best_state = None
    best_metrics = None
    t_train = time.time()
    n_train = len(y_tr_np)

    for epoch in range(1, EPOCHS + 1):
        model.train()
        perm = torch.randperm(n_train, device=device)
        total_loss = 0.0
        for start in range(0, n_train, BATCH_SIZE):
            batch_idx = perm[start:start + BATCH_SIZE]
            ch = X_tr_char[batch_idx]
            ng = X_tr_ngram[batch_idx]
            yb = y_tr[batch_idx]

            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(ch, ng)
                loss = criterion(logits, yb)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            total_loss += loss.item() * len(yb)

        scheduler.step()
        train_loss = total_loss / n_train
        val_m = evaluate(model, X_va_char, X_va_ngram, y_va_np, device)

        marker = ""
        if val_m["f1"] > best_f1:
            best_f1 = val_m["f1"]
            best_metrics = val_m
            best_state = {k: v.cpu() for k, v in model.state_dict().items()}
            marker = " *"

        elapsed = time.time() - t_train
        avg_epoch = elapsed / epoch
        eta_sec = max(0, int(round(avg_epoch * (EPOCHS - epoch))))
        eta_str = f"{eta_sec // 60:02d}m {eta_sec % 60:02d}s"

        log(f"    Epoch {epoch:03d}/{EPOCHS} | TrainLoss: {train_loss:.4f} | "
            f"ValAcc: {val_m['acc']*100:.2f}% | ValF1: {val_m['f1']:.4f} | "
            f"ValAUC: {val_m['auc']:.4f} | ETA: {eta_str}{marker}")

    total_time = time.time() - t_train
    log(f"\n[+] 100-epoch Neural Net training completed in {total_time:.2f}s")
    log("    --------------------------------------------------")
    log(f"    Best Val Accuracy  : {best_metrics['acc']*100:.2f}%")
    log(f"    Best Val Precision : {best_metrics['prec']*100:.2f}%")
    log(f"    Best Val Recall    : {best_metrics['rec']*100:.2f}%")
    log(f"    Best Val F1-Score  : {best_metrics['f1']:.4f}")
    log(f"    Best Val ROC-AUC   : {best_metrics['auc']:.4f}")
    log(f"    Confusion Matrix:\n{best_metrics['cm']}")
    log("    --------------------------------------------------")

    save_path = os.path.join(models_dir, "phishing_detector_nn.pt")
    torch.save({
        "state_dict": best_state,
        "max_char_len": MAX_CHAR_LEN,
        "n_hash_features": N_HASH_FEATURES,
        "epochs": EPOCHS,
        "metrics": {
            "accuracy": round(float(best_metrics["acc"]), 4),
            "precision": round(float(best_metrics["prec"]), 4),
            "recall": round(float(best_metrics["rec"]), 4),
            "f1_score": round(float(best_metrics["f1"]), 4),
            "roc_auc": round(float(best_metrics["auc"]), 4),
            "train_seconds": round(float(total_time), 2),
        }
    }, save_path)
    log(f"[+] Saved neural network weights to: {save_path}")

    eval_md_path = os.path.join(results_dir, "evaluation_metrics.md")
    with open(eval_md_path, "w", encoding="utf-8") as f:
        f.write("# Neural Network Training & Evaluation Report\n\n")
        f.write("- **Model:** PyTorch `PhishingNeuralNet` (Char-CNN + N-Gram MLP, 1,231,233 parameters)\n")
        f.write(f"- **Dataset:** `data/phishing-dataset/combined_reduced.json` ({len(texts):,} unique samples)\n")
        f.write("- **Train/Test Split:** 80% / 20% Stratified\n")
        f.write(f"- **Epochs:** {EPOCHS} (`{total_time:.2f}s` on `{device}`)\n\n")
        f.write("## Validation Performance (Best Checkpoint)\n\n")
        f.write(f"- **Accuracy:** {best_metrics['acc']*100:.2f}%\n")
        f.write(f"- **Precision:** {best_metrics['prec']*100:.2f}%\n")
        f.write(f"- **Recall:** {best_metrics['rec']*100:.2f}%\n")
        f.write(f"- **F1-Score:** {best_metrics['f1']:.4f}\n")
        f.write(f"- **ROC-AUC:** {best_metrics['auc']:.4f}\n\n")
        cm = best_metrics["cm"]
        f.write("## Confusion Matrix\n\n")
        f.write(f"- True Negatives: **{cm[0,0]:,}**\n")
        f.write(f"- False Positives: **{cm[0,1]:,}**\n")
        f.write(f"- False Negatives: **{cm[1,0]:,}**\n")
        f.write(f"- True Positives: **{cm[1,1]:,}**\n")
    log(f"[+] Updated evaluation report at: {eval_md_path}")
    log_file.close()


if __name__ == "__main__":
    main()
