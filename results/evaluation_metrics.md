# Neural Network Training & Evaluation Report

- **Model:** PyTorch `PhishingNeuralNet` (Char-CNN + N-Gram MLP, 1,231,233 parameters)
- **Dataset:** `data/phishing-dataset/combined_reduced.json` (77,438 unique samples)
- **Train/Test Split:** 80% / 20% Stratified
- **Epochs:** 100 (`6959.36s` on `cuda`)

## Validation Performance (Best Checkpoint)

- **Accuracy:** 95.56%
- **Precision:** 95.28%
- **Recall:** 94.08%
- **F1-Score:** 0.9467
- **ROC-AUC:** 0.9860

## Confusion Matrix

- True Negatives: **8,684**
- False Positives: **303**
- False Negatives: **385**
- True Positives: **6,116**
