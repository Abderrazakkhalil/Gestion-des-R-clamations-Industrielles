#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script d'évaluation détaillée du modèle CamemBERT fine-tuné.
Génère des rapports complets et des visualisations des performances.
"""

import os
import pandas as pd
import numpy as np
import torch
import json
from sklearn.metrics import (
    classification_report, 
    confusion_matrix,
    accuracy_score,
    precision_recall_fscore_support
)
import matplotlib.pyplot as plt
import seaborn as sns
from transformers import CamembertTokenizer, CamembertForSequenceClassification
from datasets import Dataset
from tqdm import tqdm
import argparse

def charger_modele(model_path):
    """Charge le modèle et le tokenizer."""
    print(f"Chargement du modèle depuis {model_path}")
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = CamembertTokenizer.from_pretrained(model_path)
    model = CamembertForSequenceClassification.from_pretrained(model_path)
    model.to(device)
    model.eval()
    
    # Chargement des métadonnées
    with open(os.path.join(model_path, 'metadata.json'), 'r') as f:
        metadata = json.load(f)
    
    return model, tokenizer, metadata, device

def charger_donnees_test(csv_path, target_classes):
    """Charge les données de test depuis le CSV."""
    df = pd.read_csv(csv_path, delimiter=';', encoding='utf-8')
    
    # Préparation des données (même que train)
    df['text'] = df['Titre'].fillna('') + ' ' + df['Description'].fillna('')
    df['text'] = df['text'].str.lower().apply(lambda x: ' '.join(x.split()))
    
    # Filtrage des classes
    df = df[df['Service'].isin(target_classes)].copy()
    
    # Mapping des labels
    label2id = {label: idx for idx, label in enumerate(target_classes)}
    df['label'] = df['Service'].map(label2id)
    
    return df

def predire(model, tokenizer, texts, device, batch_size=16, max_length=256):
    """Effectue les prédictions par batch."""
    all_predictions = []
    all_probabilities = []
    
    for i in tqdm(range(0, len(texts), batch_size), desc="Prédiction"):
        batch_texts = texts[i:i+batch_size]
        
        inputs = tokenizer(
            batch_texts,
            padding='max_length',
            truncation=True,
            max_length=max_length,
            return_tensors='pt'
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = model(**inputs)
            logits = outputs.logits
            probas = torch.softmax(logits, dim=-1)
            preds = torch.argmax(logits, dim=-1)
        
        all_predictions.extend(preds.cpu().numpy())
        all_probabilities.extend(probas.cpu().numpy())
    
    return np.array(all_predictions), np.array(all_probabilities)

def plot_confusion_matrix(cm, class_names, output_path='confusion_matrix_detailed.png'):
    """Génère une matrice de confusion détaillée."""
    plt.figure(figsize=(12, 10))
    
    # Normalisation par ligne (rappel)
    cm_normalized = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
    
    # Création du heatmap
    sns.heatmap(
        cm_normalized,
        annot=cm,  # Affiche les valeurs brutes
        fmt='d',
        cmap='Blues',
        xticklabels=class_names,
        yticklabels=class_names,
        cbar_kws={'label': 'Pourcentage (rappel)'}
    )
    
    plt.title('Matrice de Confusion (valeurs brutes, couleur = rappel normalisé)', fontsize=14)
    plt.ylabel('Vraie classe', fontsize=12)
    plt.xlabel('Classe prédite', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Matrice de confusion sauvegardée: {output_path}")
    plt.close()

def plot_metrics_per_class(metrics_df, output_path='metrics_per_class.png'):
    """Visualise les métriques par classe."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    metrics = ['Precision', 'Recall', 'F1-Score']
    colors = ['#3498db', '#e74c3c', '#2ecc71']
    
    for ax, metric, color in zip(axes, metrics, colors):
        bars = ax.barh(metrics_df['Classe'], metrics_df[metric], color=color, alpha=0.7)
        ax.set_xlabel(metric, fontsize=12)
        ax.set_xlim([0, 1])
        ax.grid(axis='x', alpha=0.3)
        
        # Ajout des valeurs sur les barres
        for bar, value in zip(bars, metrics_df[metric]):
            ax.text(value + 0.02, bar.get_y() + bar.get_height()/2, 
                   f'{value:.3f}', va='center', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Métriques par classe sauvegardées: {output_path}")
    plt.close()

def plot_confidence_distribution(probabilities, predictions, labels, output_path='confidence_distribution.png'):
    """Visualise la distribution des scores de confiance."""
    # Calcul des confidences (probabilité de la classe prédite)
    confidences = probabilities[np.arange(len(predictions)), predictions]
    
    # Séparation correctes/incorrectes
    correct = predictions == labels
    conf_correct = confidences[correct]
    conf_incorrect = confidences[~correct]
    
    plt.figure(figsize=(12, 5))
    
    # Distribution globale
    plt.subplot(1, 2, 1)
    plt.hist(confidences, bins=50, alpha=0.7, color='blue', edgecolor='black')
    plt.axvline(confidences.mean(), color='red', linestyle='--', 
                label=f'Moyenne: {confidences.mean():.3f}')
    plt.xlabel('Score de confiance', fontsize=12)
    plt.ylabel('Fréquence', fontsize=12)
    plt.title('Distribution des scores de confiance', fontsize=14)
    plt.legend()
    plt.grid(alpha=0.3)
    
    # Comparaison correct/incorrect
    plt.subplot(1, 2, 2)
    plt.hist(conf_correct, bins=30, alpha=0.6, color='green', 
             label=f'Correct (n={len(conf_correct)})', edgecolor='black')
    plt.hist(conf_incorrect, bins=30, alpha=0.6, color='red', 
             label=f'Incorrect (n={len(conf_incorrect)})', edgecolor='black')
    plt.xlabel('Score de confiance', fontsize=12)
    plt.ylabel('Fréquence', fontsize=12)
    plt.title('Confiance: Prédictions correctes vs incorrectes', fontsize=14)
    plt.legend()
    plt.grid(alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Distribution de confiance sauvegardée: {output_path}")
    plt.close()

def generer_rapport(labels, predictions, probabilities, class_names, output_path='rapport_evaluation.txt'):
    """Génère un rapport textuel détaillé."""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("RAPPORT D'ÉVALUATION DU MODÈLE CAMEMBERT - CLASSIFICATION DE RÉCLAMATIONS\n")
        f.write("=" * 80 + "\n\n")
        
        # Métriques globales
        accuracy = accuracy_score(labels, predictions)
        precision, recall, f1, support = precision_recall_fscore_support(
            labels, predictions, average='macro', zero_division=0
        )
        
        f.write("MÉTRIQUES GLOBALES\n")
        f.write("-" * 80 + "\n")
        f.write(f"Accuracy:         {accuracy:.4f}\n")
        f.write(f"Precision (macro): {precision:.4f}\n")
        f.write(f"Recall (macro):    {recall:.4f}\n")
        f.write(f"F1-Score (macro):  {f1:.4f}\n\n")
        
        # Rapport de classification sklearn
        f.write("RAPPORT DÉTAILLÉ PAR CLASSE\n")
        f.write("-" * 80 + "\n")
        report = classification_report(
            labels, predictions, 
            target_names=class_names, 
            zero_division=0
        )
        f.write(report)
        f.write("\n")
        
        # Statistiques de confiance
        confidences = probabilities[np.arange(len(predictions)), predictions]
        correct = predictions == labels
        
        f.write("STATISTIQUES DE CONFIANCE\n")
        f.write("-" * 80 + "\n")
        f.write(f"Confiance moyenne (toutes):     {confidences.mean():.4f}\n")
        f.write(f"Confiance moyenne (correctes):  {confidences[correct].mean():.4f}\n")
        f.write(f"Confiance moyenne (incorrectes): {confidences[~correct].mean():.4f}\n")
        f.write(f"Écart-type confiance:           {confidences.std():.4f}\n\n")
        
        # Analyse des erreurs
        f.write("ANALYSE DES ERREURS\n")
        f.write("-" * 80 + "\n")
        f.write(f"Nombre total de prédictions:  {len(labels)}\n")
        f.write(f"Prédictions correctes:        {correct.sum()} ({100*correct.sum()/len(labels):.2f}%)\n")
        f.write(f"Prédictions incorrectes:      {(~correct).sum()} ({100*(~correct).sum()/len(labels):.2f}%)\n")
        
    print(f"✓ Rapport d'évaluation sauvegardé: {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Évaluation du modèle CamemBERT')
    parser.add_argument(
        '--model_path',
        type=str,
        default='saved_model/camembert_reclam',
        help='Chemin vers le modèle'
    )
    parser.add_argument(
        '--csv_path',
        type=str,
        default='dataset_reclamations_industrie.csv',
        help='Chemin vers le dataset CSV'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default='evaluation_results',
        help='Dossier de sortie pour les résultats'
    )
    
    args = parser.parse_args()
    
    # Création du dossier de sortie
    os.makedirs(args.output_dir, exist_ok=True)
    
    print("=" * 80)
    print("ÉVALUATION DU MODÈLE CAMEMBERT")
    print("=" * 80 + "\n")
    
    # Chargement du modèle
    model, tokenizer, metadata, device = charger_modele(args.model_path)
    class_names = metadata['classes']
    max_length = metadata['max_length']
    
    # Chargement des données
    df = charger_donnees_test(args.csv_path, class_names)
    print(f"✓ Dataset chargé: {len(df)} échantillons\n")
    
    # Prédictions
    predictions, probabilities = predire(
        model, tokenizer, df['text'].tolist(), device, max_length=max_length
    )
    labels = df['label'].values
    
    # Génération des visualisations
    print("\nGénération des visualisations...")
    
    # Matrice de confusion
    cm = confusion_matrix(labels, predictions)
    plot_confusion_matrix(
        cm, class_names, 
        os.path.join(args.output_dir, 'confusion_matrix_detailed.png')
    )
    
    # Métriques par classe
    precision, recall, f1, support = precision_recall_fscore_support(
        labels, predictions, labels=list(range(len(class_names))), zero_division=0
    )
    metrics_df = pd.DataFrame({
        'Classe': class_names,
        'Precision': precision,
        'Recall': recall,
        'F1-Score': f1,
        'Support': support
    })
    metrics_df.to_csv(os.path.join(args.output_dir, 'metrics_per_class.csv'), index=False)
    plot_metrics_per_class(
        metrics_df, 
        os.path.join(args.output_dir, 'metrics_per_class.png')
    )
    
    # Distribution de confiance
    plot_confidence_distribution(
        probabilities, predictions, labels,
        os.path.join(args.output_dir, 'confidence_distribution.png')
    )
    
    # Rapport textuel
    generer_rapport(
        labels, predictions, probabilities, class_names,
        os.path.join(args.output_dir, 'rapport_evaluation.txt')
    )
    
    print("\n" + "=" * 80)
    print(f"ÉVALUATION TERMINÉE - Résultats dans '{args.output_dir}/'")
    print("=" * 80)

if __name__ == "__main__":
    main()