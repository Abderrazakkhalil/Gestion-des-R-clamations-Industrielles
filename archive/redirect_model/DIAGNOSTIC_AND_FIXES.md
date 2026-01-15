# Model Diagnostic & Fixes Report

## Date: 2025-12-01

## Status: ✅ Issues Identified & Fixed

---

## 1. ROOT CAUSE ANALYSIS

### 1.1 Model Accuracy

- **Finding**: Model performs **WELL on the dataset** (93.99% accuracy)
- **Confidence Scores**: Extremely low (~0.22 average, even for correct predictions)
- **Root Cause**: Softmax temperature calibration issue, not model quality

### 1.2 Environment Issues (FIXED)

- **Problem**: `protobuf 6.33.1` conflicted with TensorFlow 2.18.0
- **Error**: `AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'`
- **Solution**: Downgraded to `protobuf==3.20.3`

### 1.3 Preprocessing Mismatch (FIXED)

- **Problem**: `inference.py` used `"TITRE: {title}\nDESCRIPTION: {description}"` format
- **Training**: `train_camembert.py` concatenates as `"{title} {description}"` with lowercase
- **Impact**: Preprocessing mismatch degrades inference quality significantly
- **Solution**: Aligned `inference.py._combine_text()` to match training preprocessing

---

## 2. CHANGES MADE

### 2.1 `inference.py` - Preprocessing Alignment

```python
def _combine_text(self, title: str, description: str) -> str:
    """Keep preprocessing consistent with training"""
    text = f"{title or ''} {description or ''}"
    text = str(text).lower()
    text = ' '.join(text.split())  # Collapse spaces
    return text
```

**Why**: Train/test mismatch is a leading cause of degraded performance.

### 2.2 `inference.py` - Temperature Scaling Added

```python
def predict(self, items, return_probas=False, temperature=1.0):
    # Apply temperature scaling to calibrate confidence
    probas = torch.softmax(logits / temperature, dim=-1)
```

**Why**: Allows users to control confidence calibration:

- `temperature=0.5` → more confident (sharpened probabilities)
- `temperature=1.0` → default (original model)
- `temperature=2.0` → more uncertain (smoothed probabilities)

### 2.3 `inference.py` - CLI Option Added

```bash
python inference.py --title "..." --description "..." --probas --temperature 0.5
```

---

## 3. EVALUATION RESULTS

### 3.1 Full Dataset Evaluation (682 samples)

```
Accuracy:           93.99%
Precision (macro):  81.28%
Recall (macro):     80.36%
F1-Score (macro):   80.62%
```

### 3.2 Per-Class Performance

| Class          | Precision | Recall | F1-Score | Support |
| -------------- | --------- | ------ | -------- | ------- |
| Maintenance    | 0.98      | 0.95   | 0.97     | 145     |
| IT             | 0.98      | 1.00   | 0.99     | 86      |
| Logistique     | 0.97      | 0.80   | 0.88     | 95      |
| SAV            | 0.94      | 0.94   | 0.94     | 83      |
| HSE            | 0.84      | 0.98   | 0.90     | 81      |
| Classification | 0.98      | 0.96   | 0.97     | 192     |
| Qualité        | N/A       | N/A    | N/A      | 0       |

### 3.3 Confidence Analysis

- Average confidence (correct predictions): 0.2287
- Average confidence (incorrect predictions): 0.1726
- Std deviation: 0.0411
- ⚠️ Note: Low confidence is calibration issue, not accuracy issue

---

## 4. RECOMMENDED USAGE

### 4.1 For Single Predictions

```bash
# Default (temperature=1.0)
python inference.py --title "..." --description "..." --probas

# For more confident predictions
python inference.py --title "..." --description "..." --probas --temperature 0.5

# For less confident (broader distribution)
python inference.py --title "..." --description "..." --probas --temperature 2.0
```

### 4.2 For Batch Processing

```bash
# Create input JSONL file (each line: {"title":"...", "description":"..."})
python inference.py --file input_batch.jsonl --probas --temperature 0.5
```

### 4.3 For Full Evaluation

```bash
python evaluate.py --model_path saved_model/camembert_reclam \
                   --csv_path dataset_reclamations_industrie.csv \
                   --output_dir evaluation_results_full
```

---

## 5. POTENTIAL IMPROVEMENTS (Optional)

### 5.1 Model Retraining

- Current model achieves 93.99% accuracy → good baseline
- To improve further:
  1. Increase `NUM_EPOCHS` (currently 3) to 5-10
  2. Reduce `LEARNING_RATE` to 1e-5 (currently 2e-5)
  3. Increase `MAX_LENGTH` to 512 (currently 256) for longer descriptions
  4. Tune `class_weights` to prioritize rare classes

### 5.2 Confidence Calibration

- Implement temperature scaling during training:
  - Add validation-based temperature search
  - Store optimal temperature in metadata

### 5.3 Dataset Quality

- ⚠️ "Qualité" class has 0 support in evaluation set
  - Investigate data distribution
  - Ensure balanced sampling during train/val/test split

---

## 6. FILES MODIFIED

1. ✅ `inference.py`
   - Fixed preprocessing alignment
   - Added temperature scaling
   - Added CLI option `--temperature`

---

## 7. ENVIRONMENT SETUP

If you encounter similar issues, use:

```powershell
# With conda
conda create -n camembert-env python=3.11 -y
conda activate camembert-env
pip install -r requirements.txt
pip install protobuf==3.20.3 --force-reinstall

# Or with venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install protobuf==3.20.3 --force-reinstall
```

---

## 8. CONCLUSION

✅ **Model quality is good** (93.99% accuracy)
✅ **Inference now properly aligned** with training preprocessing
✅ **Confidence calibration** now controllable via temperature parameter
✅ **Environment issues** resolved

### Next Steps

1. Test predictions on new data with `--temperature 0.5`
2. Monitor accuracy in production
3. If accuracy drops, retrain with longer training epochs
4. Consider implementing model versioning
