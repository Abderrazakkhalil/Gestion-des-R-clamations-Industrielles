#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exemple d'inférence utilisant le modèle exporté en ONNX.
Plus rapide et plus léger que PyTorch pour le déploiement en production.
"""

import numpy as np
import onnxruntime as ort
from transformers import CamembertTokenizer
import json
import os

class ONNXReclamationClassifier:
    """Classificateur de réclamations utilisant ONNX Runtime."""
    
    def __init__(self, model_dir: str = "saved_model/camembert_reclam"):
        """
        Initialise le classificateur ONNX.
        
        Args:
            model_dir: Répertoire contenant le modèle ONNX et le tokenizer
        """
        onnx_path = os.path.join(model_dir, "model.onnx")
        
        if not os.path.exists(onnx_path):
            raise FileNotFoundError(
                f"Modèle ONNX non trouvé: {onnx_path}\n"
                "Exportez d'abord le modèle avec: python export_model.py --format onnx"
            )
        
        print(f"Chargement du modèle ONNX depuis {onnx_path}")
        
        # Configuration ONNX Runtime pour optimisation
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        # Providers : utilise CUDA si disponible, sinon CPU
        providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
        
        # Création de la session ONNX
        self.session = ort.InferenceSession(
            onnx_path, 
            sess_options=sess_options,
            providers=providers
        )
        
        print(f"Provider utilisé: {self.session.get_providers()[0]}")
        
        # Chargement du tokenizer
        self.tokenizer = CamembertTokenizer.from_pretrained(model_dir)
        
        # Chargement des métadonnées
        metadata_path = os.path.join(model_dir, 'metadata.json')
        with open(metadata_path, 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)
        
        self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
        self.max_length = self.metadata.get('max_length', 256)
        
        print(f"Modèle chargé. Classes: {list(self.id2label.values())}")
    
    def predict(self, texts: list, return_probas: bool = False) -> list:
        """
        Prédit les classes pour une liste de textes.
        
        Args:
            texts: Liste de textes à classifier
            return_probas: Si True, retourne aussi les probabilités
        
        Returns:
            Liste de dictionnaires avec les prédictions
        """
        # Tokenization
        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='np'
        )
        
        # Préparation des inputs pour ONNX
        onnx_inputs = {
            'input_ids': inputs['input_ids'].astype(np.int64),
            'attention_mask': inputs['attention_mask'].astype(np.int64)
        }
        
        # Inférence ONNX
        outputs = self.session.run(None, onnx_inputs)
        logits = outputs[0]
        
        # Calcul des probabilités avec softmax
        exp_logits = np.exp(logits - np.max(logits, axis=1, keepdims=True))
        probas = exp_logits / np.sum(exp_logits, axis=1, keepdims=True)
        
        # Classe prédite
        predicted_classes = np.argmax(logits, axis=1)
        
        # Formatage des résultats
        results = []
        for i, text in enumerate(texts):
            pred_class_id = int(predicted_classes[i])
            pred_class = self.id2label[pred_class_id]
            
            result = {
                'text': text,
                'predicted_class': pred_class,
                'class_id': pred_class_id
            }
            
            if return_probas:
                proba_dict = {
                    self.id2label[j]: float(probas[i][j])
                    for j in range(len(self.id2label))
                }
                result['probabilities'] = proba_dict
                result['confidence'] = float(probas[i][pred_class_id])
            
            results.append(result)
        
        return results
    
    def predict_single(self, text: str, return_probas: bool = False) -> dict:
        """
        Prédit la classe pour un seul texte.
        
        Args:
            text: Texte à classifier
            return_probas: Si True, retourne aussi les probabilités
        
        Returns:
            Dictionnaire avec la prédiction
        """
        return self.predict([text], return_probas=return_probas)[0]
    
    def benchmark(self, texts: list, n_iterations: int = 100):
        """
        Benchmark de performance du modèle ONNX.
        
        Args:
            texts: Liste de textes pour le benchmark
            n_iterations: Nombre d'itérations
        """
        import time
        
        print(f"\nBenchmark sur {n_iterations} itérations...")
        print(f"Nombre de textes par batch: {len(texts)}")
        
        # Warm-up
        for _ in range(5):
            self.predict(texts)
        
        # Mesure du temps
        start = time.time()
        for _ in range(n_iterations):
            self.predict(texts)
        end = time.time()
        
        total_time = end - start
        avg_time = total_time / n_iterations
        throughput = len(texts) * n_iterations / total_time
        
        print(f"\nRésultats:")
        print(f"  Temps total: {total_time:.2f}s")
        print(f"  Temps moyen par batch: {avg_time*1000:.2f}ms")
        print(f"  Débit: {throughput:.1f} textes/seconde")


def main():
    """Exemple d'utilisation du classificateur ONNX."""
    
    print("=" * 70)
    print("EXEMPLE D'INFÉRENCE AVEC ONNX")
    print("=" * 70)
    
    # Initialisation du classificateur
    try:
        classifier = ONNXReclamationClassifier("saved_model/camembert_reclam")
    except FileNotFoundError as e:
        print(f"\n❌ Erreur: {e}")
        return
    
    # Exemples de textes
    exemples = [
        "Le système informatique est en panne depuis ce matin",
        "Problème de maintenance sur la machine de production ligne 3",
        "Défaut qualité détecté sur le lot numéro 45678",
        "Retard de livraison de la commande client ABC123",
        "Accident du travail dans l'atelier, blessure légère",
        "Le service client ne répond pas aux demandes",
        "Erreur dans le modèle de prédiction des ventes"
    ]
    
    print("\n" + "-" * 70)
    print("PRÉDICTIONS")
    print("-" * 70)
    
    # Prédictions avec probabilités
    results = classifier.predict(exemples, return_probas=True)
    
    for i, result in enumerate(results, 1):
        print(f"\n[{i}] Texte: {result['text']}")
        print(f"    ✓ Classe: {result['predicted_class']}")
        print(f"    ✓ Confiance: {result['confidence']:.2%}")
        
        # Top 3 probabilités
        top3 = sorted(
            result['probabilities'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]
        print("    ✓ Top 3:")
        for classe, proba in top3:
            print(f"       - {classe}: {proba:.2%}")
    
    # Benchmark de performance
    print("\n" + "-" * 70)
    print("BENCHMARK DE PERFORMANCE")
    print("-" * 70)
    
    classifier.benchmark(exemples[:3], n_iterations=100)
    
    print("\n" + "=" * 70)
    print("EXEMPLE TERMINÉ")
    print("=" * 70)


if __name__ == "__main__":
    main()