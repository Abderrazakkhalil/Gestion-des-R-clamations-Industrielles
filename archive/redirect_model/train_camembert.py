#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de fine-tuning de CamemBERT pour la classification de réclamations industrielles.
Dataset: dataset_reclamations_industrie.csv (délimiteur ';', encodage UTF-8)
Classes: Maintenance, Qualité, IT, Logistique, SAV, HSE, Classificateur_model
"""

import os
import pandas as pd
import numpy as np
import torch
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight
from transformers import (
    CamembertTokenizer,
    CamembertForSequenceClassification,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback
)
from datasets import Dataset, DatasetDict
import logging
import json
import matplotlib.pyplot as plt
import seaborn as sns

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Hyperparamètres
RANDOM_STATE = 42
MAX_LENGTH = 256
BATCH_SIZE = 16
LEARNING_RATE = 2e-5
NUM_EPOCHS = 3
WEIGHT_DECAY = 0.01
WARMUP_RATIO = 0.1
MODEL_NAME = "camembert-base"
OUTPUT_DIR = "saved_model/camembert_reclam"

# Classes cibles (synchronisées avec le générateur de données)
TARGET_CLASSES = ['Maintenance', 'Qualité', 'IT', 'Logistique', 'SAV', 'HSE', 'Classification']

# Seed pour reproductibilité
np.random.seed(RANDOM_STATE)
torch.manual_seed(RANDOM_STATE)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(RANDOM_STATE)

def nettoyage_texte(texte):
    """Nettoyage léger du texte: lowercase et suppression des espaces multiples."""
    if pd.isna(texte):
        return ""
    texte = str(texte).lower()
    texte = ' '.join(texte.split())  # Suppression espaces multiples
    return texte

def charger_et_preparer_donnees(chemin_csv):
    """Charge et prépare le dataset CSV."""
    logger.info(f"Chargement du dataset depuis {chemin_csv}")
    
    # Chargement du CSV
    df = pd.read_csv(chemin_csv, delimiter=';', encoding='utf-8')
    logger.info(f"Dataset chargé: {len(df)} lignes")
    
    # Concaténation Titre + Description
    df['text'] = df['Titre'].fillna('') + ' ' + df['Description'].fillna('')
    df['text'] = df['text'].apply(nettoyage_texte)
    
    # Filtrage des classes cibles
    df = df[df['Service'].isin(TARGET_CLASSES)].copy()
    logger.info(f"Après filtrage des classes: {len(df)} lignes")
    
    # Vérification de la distribution des classes
    logger.info(f"Distribution des classes:\n{df['Service'].value_counts()}")
    
    # Création du mapping label -> id
    label2id = {label: idx for idx, label in enumerate(TARGET_CLASSES)}
    id2label = {idx: label for label, idx in label2id.items()}
    
    df['label'] = df['Service'].map(label2id)
    
    # Suppression des lignes avec texte vide
    df = df[df['text'].str.strip() != ''].reset_index(drop=True)
    
    logger.info(f"Dataset final: {len(df)} lignes")
    
    return df, label2id, id2label

def split_dataset(df):
    """Split stratifié train/val/test (70/15/15)."""
    logger.info("Split du dataset (70/15/15)")
    
    # Split train + temp (70/30)
    train_df, temp_df = train_test_split(
        df, 
        test_size=0.3, 
        stratify=df['label'], 
        random_state=RANDOM_STATE
    )
    
    # Split temp en val + test (50/50 de 30% = 15/15)
    val_df, test_df = train_test_split(
        temp_df, 
        test_size=0.5, 
        stratify=temp_df['label'], 
        random_state=RANDOM_STATE
    )
    
    logger.info(f"Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}")
    
    return train_df, val_df, test_df

def calcul_class_weights(train_df):
    """Calcule les poids des classes pour gérer le déséquilibre."""
    labels = train_df['label'].values
    class_weights = compute_class_weight(
        class_weight='balanced',
        classes=np.unique(labels),
        y=labels
    )
    logger.info(f"Class weights calculés: {class_weights}")
    return torch.tensor(class_weights, dtype=torch.float)

def tokenize_function(examples, tokenizer):
    """Fonction de tokenization."""
    return tokenizer(
        examples['text'],
        padding='max_length',
        truncation=True,
        max_length=MAX_LENGTH
    )

def compute_metrics(pred):
    """Calcul des métriques (accuracy, precision, recall, f1_macro)."""
    labels = pred.label_ids
    preds = pred.predictions.argmax(-1)
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, preds, average='macro', zero_division=0
    )
    acc = accuracy_score(labels, preds)
    
    return {
        'accuracy': acc,
        'precision_macro': precision,
        'recall_macro': recall,
        'f1_macro': f1,
    }

class CustomTrainer(Trainer):
    """Trainer personnalisé pour appliquer les class weights."""
    def __init__(self, *args, class_weights=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.class_weights = class_weights
    
    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits
        
        if self.class_weights is not None:
            loss_fct = torch.nn.CrossEntropyLoss(weight=self.class_weights.to(logits.device))
        else:
            loss_fct = torch.nn.CrossEntropyLoss()
        
        loss = loss_fct(logits, labels)
        return (loss, outputs) if return_outputs else loss

def main():
    logger.info("=" * 80)
    logger.info("DÉBUT DU FINE-TUNING DE CAMEMBERT")
    logger.info("=" * 80)
    
    # Vérification GPU (forcer CPU si problèmes)
    try:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    except:
        device = "cpu"
        logger.warning("Forçage du CPU suite à une erreur CUDA")
    logger.info(f"Device utilisé: {device}")
    
    # 1. Chargement et préparation des données
    df, label2id, id2label = charger_et_preparer_donnees("dataset_reclamations_industrie.csv")
    train_df, val_df, test_df = split_dataset(df)
    
    # 2. Calcul des class weights
    class_weights = calcul_class_weights(train_df)
    
    # 3. Chargement du tokenizer et du modèle
    logger.info(f"Chargement du tokenizer et modèle: {MODEL_NAME}")
    tokenizer = CamembertTokenizer.from_pretrained(MODEL_NAME)
    model = CamembertForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(TARGET_CLASSES),
        id2label=id2label,
        label2id=label2id
    )
    
    # 4. Conversion en Dataset HuggingFace
    train_dataset = Dataset.from_pandas(train_df[['text', 'label']])
    val_dataset = Dataset.from_pandas(val_df[['text', 'label']])
    test_dataset = Dataset.from_pandas(test_df[['text', 'label']])
    
    # 5. Tokenization
    logger.info("Tokenization des datasets")
    train_dataset = train_dataset.map(
        lambda x: tokenize_function(x, tokenizer), 
        batched=True
    )
    val_dataset = val_dataset.map(
        lambda x: tokenize_function(x, tokenizer), 
        batched=True
    )
    test_dataset = test_dataset.map(
        lambda x: tokenize_function(x, tokenizer), 
        batched=True
    )
    
    # Format pour PyTorch
    train_dataset.set_format('torch', columns=['input_ids', 'attention_mask', 'label'])
    val_dataset.set_format('torch', columns=['input_ids', 'attention_mask', 'label'])
    test_dataset.set_format('torch', columns=['input_ids', 'attention_mask', 'label'])
    
    # 6. Configuration du training
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        num_train_epochs=NUM_EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        learning_rate=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
        warmup_ratio=WARMUP_RATIO,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        greater_is_better=True,
        logging_dir='./logs',
        logging_steps=10,
        seed=RANDOM_STATE,
        fp16=torch.cuda.is_available(),  # Mixed precision si GPU disponible
        report_to="none",
        save_total_limit=2,
    )
    
    # 7. Création du Trainer
    trainer = CustomTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics,
        class_weights=class_weights,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)]
    )
    
    # 8. Entraînement
    logger.info("Début de l'entraînement")
    trainer.train()
    
    # 9. Évaluation sur le test set
    logger.info("Évaluation sur le test set")
    test_results = trainer.evaluate(test_dataset)
    logger.info(f"Résultats test: {test_results}")
    
    # 10. Prédictions pour la matrice de confusion
    predictions = trainer.predict(test_dataset)
    preds = predictions.predictions.argmax(-1)
    labels = predictions.label_ids
    
    # Matrice de confusion
    cm = confusion_matrix(labels, preds)
    plt.figure(figsize=(10, 8))
    sns.heatmap(
        cm, 
        annot=True, 
        fmt='d', 
        cmap='Blues',
        xticklabels=TARGET_CLASSES,
        yticklabels=TARGET_CLASSES
    )
    plt.title('Matrice de Confusion')
    plt.ylabel('Vraie classe')
    plt.xlabel('Classe prédite')
    plt.tight_layout()
    plt.savefig('confusion_matrix.png')
    logger.info("Matrice de confusion sauvegardée: confusion_matrix.png")
    
    # Métriques par classe
    precision, recall, f1, support = precision_recall_fscore_support(
        labels, preds, labels=list(range(len(TARGET_CLASSES))), zero_division=0
    )
    
    metrics_per_class = pd.DataFrame({
        'Classe': TARGET_CLASSES,
        'Precision': precision,
        'Recall': recall,
        'F1-Score': f1,
        'Support': support
    })
    
    logger.info(f"\nMétriques par classe:\n{metrics_per_class.to_string()}")
    metrics_per_class.to_csv('metrics_per_class.csv', index=False)
    
    # 11. Sauvegarde du modèle et tokenizer
    logger.info(f"Sauvegarde du modèle dans {OUTPUT_DIR}")
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    # Sauvegarde des métadonnées
    metadata = {
        'model_name': MODEL_NAME,
        'num_classes': len(TARGET_CLASSES),
        'classes': TARGET_CLASSES,
        'label2id': label2id,
        'id2label': id2label,
        'max_length': MAX_LENGTH,
        'test_accuracy': float(test_results['eval_accuracy']),
        'test_f1_macro': float(test_results['eval_f1_macro']),
    }
    
    with open(os.path.join(OUTPUT_DIR, 'metadata.json'), 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    
    logger.info("=" * 80)
    logger.info("ENTRAÎNEMENT TERMINÉ AVEC SUCCÈS")
    logger.info("=" * 80)

if __name__ == "__main__":
    main()