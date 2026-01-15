# 🤖 CamemBERT Fine-tuning pour Classification de Réclamations

Projet complet de fine-tuning du modèle CamemBERT pour classifier automatiquement des réclamations industrielles en 7 catégories.

## 📋 Table des matières

- [Vue d'ensemble](#vue-densemble)
- [Installation](#installation)
- [Structure du projet](#structure-du-projet)
- [Utilisation](#utilisation)
- [Export et déploiement](#export-et-déploiement)
- [Réutilisation du modèle](#réutilisation-du-modèle)
- [Performances](#performances)

## 🎯 Vue d'ensemble

Ce projet permet de :
- ✅ Fine-tuner CamemBERT sur un dataset personnalisé de réclamations
- ✅ Classifier automatiquement les réclamations en 7 catégories
- ✅ Exporter le modèle en ONNX et TorchScript pour le déploiement
- ✅ Évaluer les performances avec métriques détaillées et visualisations

### Classes cibles

1. **Maintenance** - Problèmes d'équipement et maintenance
2. **Qualité** - Défauts qualité et non-conformités
3. **IT** - Incidents informatiques et systèmes
4. **Logistique** - Problèmes de livraison et approvisionnement
5. **SAV** - Service après-vente et support client
6. **HSE** - Hygiène, Sécurité, Environnement
7. **Classificateur_model** - Problèmes de classification/modélisation

## 🔧 Installation

### Prérequis

- Python 3.8+
- CUDA (optionnel, pour GPU)

### Installation des dépendances

```bash
# Cloner le projet
git clone <votre-repo>
cd camembert-reclamations

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt
```

### Installation avec GPU (CUDA 11.8)

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

## 📁 Structure du projet

```
REDIRECT_MODEL/
├── train_camembert.py          # Script d'entraînement principal
├── inference.py                # Script d'inférence
├── export_model.py             # Export ONNX/TorchScript
├── evaluate.py                 # Évaluation détaillée
├── requirements.txt            # Dépendances Python
├── README.md                   # Ce fichier
├── dataset_reclamations_industrie.csv  # Dataset d'entrée
├── saved_model/                # Modèle sauvegardé
│   └── camembert_reclam/
│       ├── pytorch_model.bin   # Poids du modèle
│       ├── config.json         # Configuration
│       ├── tokenizer.json      # Tokenizer
│       ├── metadata.json       # Métadonnées
│       ├── model.onnx          # Export ONNX (optionnel)
│       └── model.pt            # Export TorchScript (optionnel)
├── evaluation_results/         # Résultats d'évaluation
│   ├── confusion_matrix_detailed.png
│   ├── metrics_per_class.png
│   ├── confidence_distribution.png
│   └── rapport_evaluation.txt
└── logs/                       # Logs d'entraînement
```

## 🚀 Utilisation

### 1. Entraînement du modèle

```bash
python train_camembert.py
```

**Paramètres par défaut :**
- Époques : 3
- Batch size : 16
- Learning rate : 2e-5
- Max length : 256 tokens
- Split : 70/15/15 (train/val/test)

**Sortie :**
- Modèle sauvegardé dans `saved_model/camembert_reclam/`
- Logs d'entraînement dans `training.log`
- Matrice de confusion : `confusion_matrix.png`
- Métriques par classe : `metrics_per_class.csv`

### 2. Inférence

#### Mode interactif

```bash
python inference.py
```

Puis entrez vos textes à classifier.

#### Mode texte unique

```bash
python inference.py --text "Le système informatique est en panne" --probas
```

#### Mode fichier batch

```bash
# Créer un fichier avec un texte par ligne
echo "Problème de maintenance sur la machine\nDéfaut qualité sur le produit" > textes.txt

python inference.py --file textes.txt --probas
```

### 3. Évaluation détaillée

```bash
python evaluate.py
```

Génère des visualisations et rapports dans `evaluation_results/`.

### 4. Export du modèle

#### Export ONNX

```bash
python export_model.py --format onnx --test
```

#### Export TorchScript

```bash
python export_model.py --format torchscript
```

#### Export les deux formats

```bash
python export_model.py --format both
```

## 🔄 Export et déploiement

### ONNX (Recommandé pour production)

```python
# Chargement du modèle ONNX
import onnxruntime as ort
from transformers import CamembertTokenizer

# Session ONNX
session = ort.InferenceSession("saved_model/camembert_reclam/model.onnx")

# Tokenizer
tokenizer = CamembertTokenizer.from_pretrained("saved_model/camembert_reclam")

# Prédiction
text = "Problème de maintenance"
inputs = tokenizer(text, padding='max_length', truncation=True, 
                   max_length=256, return_tensors='np')

outputs = session.run(None, {
    'input_ids': inputs['input_ids'],
    'attention_mask': inputs['attention_mask']
})

predicted_class = outputs[0].argmax(-1)[0]
```

### TorchScript

```python
import torch

# Chargement du modèle TorchScript
model = torch.jit.load("saved_model/camembert_reclam/model.pt")
model.eval()

# Utilisation identique au modèle PyTorch
```

## 🔁 Réutilisation du modèle

### Dans un nouveau projet Python

```python
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import torch

# Chargement du modèle
model_path = "saved_model/camembert_reclam"
tokenizer = CamembertTokenizer.from_pretrained(model_path)
model = CamembertForSequenceClassification.from_pretrained(model_path)
model.eval()

# Fonction de prédiction
def predict(text):
    inputs = tokenizer(text, padding='max_length', truncation=True,
                      max_length=256, return_tensors='pt')
    
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        predicted_class = logits.argmax(-1).item()
    
    # Mapping ID -> Label
    id2label = model.config.id2label
    return id2label[predicted_class]

# Exemple
resultat = predict("Le système informatique ne répond plus")
print(f"Classe prédite: {resultat}")
```

### API REST avec FastAPI

```python
from fastapi import FastAPI
from pydantic import BaseModel
from inference import ReclamationClassifier

app = FastAPI()
classifier = ReclamationClassifier("saved_model/camembert_reclam")

class TextInput(BaseModel):
    text: str

@app.post("/predict")
def predict(input: TextInput):
    result = classifier.predict_single(input.text, return_probas=True)
    return result
```

## 📊 Performances

### Métriques attendues

Sur le test set (15% des données) :

- **Accuracy** : ~85-92%
- **F1-Score (macro)** : ~82-90%
- **Précision par classe** : varie selon la distribution

### Facteurs influençant les performances

- **Qualité des données** : Labels corrects et cohérents
- **Équilibre des classes** : Class weights appliqués automatiquement
- **Taille du dataset** : Minimum 100 exemples par classe recommandé
- **Longueur des textes** : Optimisé pour 256 tokens max

## 🛠️ Personnalisation

### Modifier les hyperparamètres

Éditez `train_camembert.py` :

```python
NUM_EPOCHS = 5          # Plus d'époques
BATCH_SIZE = 8          # Réduire si problème mémoire GPU
LEARNING_RATE = 3e-5    # Learning rate plus élevé
MAX_LENGTH = 512        # Textes plus longs
```

### Ajouter/modifier des classes

1. Modifier `TARGET_CLASSES` dans `train_camembert.py`
2. Réentraîner le modèle
3. Le `num_labels` sera automatiquement ajusté

### Utiliser un autre modèle BERT

```python
MODEL_NAME = "flaubert/flaubert_base_cased"  # FlauBERT
# ou
MODEL_NAME = "xlm-roberta-base"  # XLM-RoBERTa multilingue
```

## 📝 Logs et débogage

Les logs d'entraînement sont sauvegardés dans :
- `training.log` : Logs détaillés
- `logs/` : TensorBoard logs (si activé)

Visualiser avec TensorBoard :
```bash
tensorboard --logdir=./logs
```

## 🤝 Contribution

Pour contribuer :
1. Fork le projet
2. Créer une branche (`git checkout -b feature/amelioration`)
3. Commit (`git commit -m 'Ajout fonctionnalité'`)
4. Push (`git push origin feature/amelioration`)
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT.

## 🆘 Support

Pour toute question ou problème :
- Ouvrir une issue sur GitHub
- Consulter la documentation Transformers : https://huggingface.co/docs/transformers
- CamemBERT : https://huggingface.co/camembert-base

## 🙏 Remerciements

- **CamemBERT** : Modèle développé par l'INRIA et Facebook AI
- **HuggingFace** : Librairie Transformers
- **PyTorch** : Framework de deep learning

---

**Développé avec ❤️ pour faciliter la classification automatique de réclamations**