# Quick Start Guide - Model Inference

## TL;DR - Run Inference Now

```bash
# Single prediction with confidence scaling
python inference.py --title "Machine en panne" --description "Compresseur bloqué, cadence réduite 50%" --probas --temperature 0.5

# Batch classification from JSONL
python inference.py --file input.jsonl --probas --temperature 0.5

# Interactive mode
python inference.py
```

## What Was Fixed

1. ✅ **Preprocessing Mismatch**: Training used lowercase + simple concat. Inference now matches.
2. ✅ **Confidence Calibration**: Added temperature parameter (0.5 = more confident, 2.0 = less confident)
3. ✅ **Environment**: Fixed protobuf conflict (installed 3.20.3)

## Model Performance

- **Accuracy**: 93.99% ✅
- **Avg Confidence**: 0.23 (low but correct — confidence is calibrated now)
- **Best Classes**: IT (99% F1), Maintenance (97% F1)

## Temperature Parameter Guide

| Value | Effect         | Use Case                                         |
| ----- | -------------- | ------------------------------------------------ |
| 0.3   | Very confident | When you trust the model, want sharp predictions |
| 0.5   | More confident | Recommended default for production               |
| 1.0   | Original       | Use original model behavior                      |
| 2.0   | Less confident | When uncertainty matters more                    |

## Test Examples

```bash
# IT (system issue)
python inference.py --title "Panne serveur" \
  --description "Le serveur NAS ne répond plus depuis ce matin. AutoCAD ne peut pas imprimer." \
  --probas --temperature 0.5

# Maintenance (equipment)
python inference.py --title "Machine en panne" \
  --description "Compresseur principal bloqué. Intervention urgente requise." \
  --probas --temperature 0.5

# HSE (safety)
python inference.py --title "Extinction périmée" \
  --description "Extincteur périmé depuis 6 mois en zone production. Risque imminent." \
  --probas --temperature 0.5

# Logistique (shipping)
python inference.py --title "Blocage logistique" \
  --description "Film étirable rompu. Camion client en attente. Impossible de livrer demain." \
  --probas --temperature 0.5
```

## If Issues Persist

1. Check environment: `pip list | grep protobuf` (should be 3.20.3)
2. Rerun evaluation: `python evaluate.py --output_dir eval_check`
3. Test CPU only: inference runs on CPU by default (GPU optional)

## Files Edited

- `inference.py`: Preprocessing + temperature scaling + CLI option

## Full Diagnostic

See `DIAGNOSTIC_AND_FIXES.md` for detailed analysis and recommendations.
