import os
import sys
import joblib
import numpy as np
import torch
from sklearn.feature_extraction.text import HashingVectorizer

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from feature_extractor import extract_url_features
from train_nn import PhishingNeuralNet, encode_chars, MAX_CHAR_LEN, N_HASH_FEATURES


def load_detector():
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    nn_path = os.path.join(project_dir, "models", "phishing_detector_nn.pt")
    xgb_path = os.path.join(project_dir, "models", "phishing_detector_xgb.joblib")
    rf_path = os.path.join(project_dir, "models", "phishing_detector_rf.joblib")

    if os.path.exists(nn_path):
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        ckpt = torch.load(nn_path, map_location=device, weights_only=False)
        model = PhishingNeuralNet(
            n_hash=ckpt.get("n_hash_features", N_HASH_FEATURES)
        ).to(device)
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        vectorizer = HashingVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            n_features=ckpt.get("n_hash_features", N_HASH_FEATURES),
            norm="l2",
            dtype=np.float32,
        )
        return {
            "type": "nn",
            "model": model,
            "device": device,
            "vectorizer": vectorizer,
            "max_char_len": ckpt.get("max_char_len", MAX_CHAR_LEN),
        }

    model_path = xgb_path if os.path.exists(xgb_path) else rf_path
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"No trained model found in {os.path.join(project_dir, 'models')}. Run train_nn.py or train.py first!"
        )
    bundle = joblib.load(model_path)
    bundle["type"] = "tabular"
    return bundle


def inspect_url(url: str, bundle=None):
    if bundle is None:
        bundle = load_detector()

    feats = extract_url_features(url)

    if bundle.get("type") == "nn":
        device = bundle["device"]
        ch = torch.from_numpy(
            encode_chars([url], max_len=bundle["max_char_len"])
        ).to(device)
        ng = torch.from_numpy(
            bundle["vectorizer"].transform([url[:2048]]).toarray()
        ).to(device)
        with torch.no_grad():
            prob_malicious = float(torch.sigmoid(bundle["model"](ch, ng)).item())
        pred = 1 if prob_malicious >= 0.5 else 0
        confidence = prob_malicious if pred == 1 else (1.0 - prob_malicious)
    else:
        model = bundle["model"]
        feature_names = bundle["feature_names"]
        X_feats = np.array([[feats[k] for k in feature_names]], dtype=np.float32)
        pred = int(model.predict(X_feats)[0])
        prob = model.predict_proba(X_feats)[0]
        prob_malicious = float(prob[1])
        confidence = float(prob[1] if pred == 1 else prob[0])

    label_str = "MALICIOUS / PHISHING" if pred == 1 else "BENIGN (SAFE)"
    return {
        "url": url,
        "prediction": pred,
        "label": label_str,
        "confidence": round(confidence * 100, 2),
        "phishing_probability": round(prob_malicious * 100, 2),
        "extracted_features": feats,
    }


if __name__ == "__main__":
    test_urls = [
        "https://www.google.com/search?q=machine+learning+cybersecurity",
        "https://github.com/torvalds/linux",
        "http://paypal.account-verify-security-center.com/update/login.php?token=93821a",
        "http://192.168.1.105:8080/secure-login/appleid/verify.php",
        "http://chase.online-account-recovery-portal.com/auth/login.html",
        "https://scikit-learn.org/stable/modules/ensemble.html",
    ]

    if len(sys.argv) > 1:
        test_urls = [sys.argv[1]]

    print("=" * 70)
    print("      REAL-TIME URL SECURITY INSPECTION & CLASSIFICATION     ")
    print("=" * 70)

    bundle = load_detector()
    for u in test_urls:
        res = inspect_url(u, bundle)
        status_color = "[ALERT - DANGER]" if res["prediction"] == 1 else "[SAFE - VERIFIED]"
        print(f"\n{status_color} {res['label']} ({res['confidence']}% confidence)")
        print(f"URL: {res['url']}")
        print(f"Malicious Probability: {res['phishing_probability']}%")
        print(
            f"Notable Flags: Length={res['extracted_features']['url_length']} | "
            f"Dots={res['extracted_features']['count_dots']} | "
            f"IP={res['extracted_features']['has_ip']} | "
            f"Keyword Hits={res['extracted_features']['keyword_hits']} | "
            f"Entropy={res['extracted_features']['domain_entropy']}"
        )
