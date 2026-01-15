#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script d'inférence ONNX optimisé pour production.
Beaucoup plus rapide que PyTorch (~10-50x plus rapide).

Usage:
    python inference_onnx.py --title "..." --description "..." --probas
    python inference_onnx.py --file input.jsonl --probas
"""

import os
import json
import numpy as np
from typing import List, Dict
from transformers import CamembertTokenizer
import onnxruntime as ort
import argparse
import time

class ONNXReclamationClassifier:
    """Classificateur ONNX ultra-rapide pour production."""

    def __init__(self, model_path: str = "saved_model/camembert_reclam", use_gpu: bool = False):
        """
        Args:
            model_path: Chemin vers le répertoire du modèle (contient model.onnx)
            use_gpu: Utiliser GPU si disponible (nécessite onnxruntime-gpu)
        """
        print(f"Chargement du modèle ONNX depuis {model_path}")
        
        # Chargement du tokenizer
        self.tokenizer = CamembertTokenizer.from_pretrained(model_path)
        
        # Configuration ONNX Runtime
        providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'] if use_gpu else ['CPUExecutionProvider']
        
        # Chargement du modèle ONNX
        onnx_path = os.path.join(model_path, 'model.onnx')
        self.session = ort.InferenceSession(onnx_path, providers=providers)
        
        # Chargement des métadonnées
        metadata_path = os.path.join(model_path, 'metadata.json')
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
            self.max_length = self.metadata.get('max_length', 256)
        else:
            raise FileNotFoundError(f"Fichier métadonnées manquant: {metadata_path}")

        print(f"✓ Modèle ONNX chargé. Classes: {list(self.id2label.values())}")
        print(f"✓ Device: {providers[0]}")

    def _combine_text(self, title: str, description: str) -> str:
        """Combine titre + description avec le même prétraitement qu'à l'entraînement."""
        text = f"{title or ''} {description or ''}"
        text = str(text).lower()
        text = ' '.join(text.split())
        return text

    def predict(self, items: List[Dict], return_probas: bool = False, temperature: float = 1.0) -> List[Dict]:
        """
        items = [
            {"title": "...", "description": "..."},
            ...
        ]
        """
        texts = [self._combine_text(it["title"], it["description"]) for it in items]

        # Tokenization
        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='np'  # NumPy au lieu de PyTorch
        )

        # Inférence ONNX
        input_ids = inputs['input_ids'].astype(np.int64)
        attention_mask = inputs['attention_mask'].astype(np.int64)
        
        logits = self.session.run(
            None,
            {
                'input_ids': input_ids,
                'attention_mask': attention_mask
            }
        )[0]

        # Post-processing
        logits = logits / temperature
        exp_logits = np.exp(logits - np.max(logits, axis=1, keepdims=True))
        probas = exp_logits / np.sum(exp_logits, axis=1, keepdims=True)
        predicted = np.argmax(logits, axis=1)

        results = []
        for i, item in enumerate(items):
            class_id = int(predicted[i])
            label = self.id2label[class_id]

            r = {
                "title": item["title"],
                "description": item["description"],
                "predicted_class": label,
                "class_id": class_id
            }

            if return_probas:
                r["confidence"] = float(probas[i][class_id])
                r["probabilities"] = {
                    self.id2label[j]: float(probas[i][j])
                    for j in range(len(self.id2label))
                }

            results.append(r)

        return results

    def predict_single(self, title: str, description: str, return_probas: bool = False, temperature: float = 1.0):
        return self.predict([{"title": title, "description": description}], return_probas, temperature)[0]


def main():
    parser = argparse.ArgumentParser(
        description='Classificateur ONNX ultra-rapide (production)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  # Prédiction unique
  python inference_onnx.py --title "Panne serveur" --description "NAS ne répond plus"
  
  # Avec probabilités
  python inference_onnx.py --title "..." --description "..." --probas
  
  # Avec calibration de confiance
  python inference_onnx.py --title "..." --description "..." --probas --temperature 0.5
  
  # Batch depuis JSONL
  python inference_onnx.py --file input.jsonl --probas
        """
    )

    parser.add_argument("--model_path", type=str, default="saved_model/camembert_reclam")
    parser.add_argument("--title", type=str, help="Titre de la réclamation")
    parser.add_argument("--description", type=str, help="Description de la réclamation")
    parser.add_argument("--file", type=str, help="Fichier JSONL: {title:..., description:...}")
    parser.add_argument("--probas", action="store_true", help="Afficher les probabilités")
    parser.add_argument("--temperature", type=float, default=1.0, help="Temperature scaling (< 1: plus confiant)")
    parser.add_argument("--gpu", action="store_true", help="Utiliser GPU (nécessite onnxruntime-gpu)")
    parser.add_argument("--benchmark", action="store_true", help="Benchmark de vitesse")

    args = parser.parse_args()

    classifier = ONNXReclamationClassifier(args.model_path, use_gpu=args.gpu)

    # Mode benchmark
    if args.benchmark:
        print("\n" + "="*60)
        print("BENCHMARK D'INFÉRENCE ONNX")
        print("="*60)
        
        # Générer 100 exemples
        test_items = [
            {"title": f"Test titre {i}", "description": f"Test description {i}"}
            for i in range(100)
        ]
        
        start = time.time()
        results = classifier.predict(test_items)
        elapsed = time.time() - start
        
        print(f"Temps total: {elapsed:.2f}s")
        print(f"Items/seconde: {len(test_items) / elapsed:.1f}")
        print(f"Temps par item: {(elapsed / len(test_items)) * 1000:.2f}ms")
        print("="*60)

    # Mode prédiction simple
    elif args.title and args.description:
        result = classifier.predict_single(
            args.title, 
            args.description, 
            return_probas=args.probas,
            temperature=args.temperature
        )

        print("\n=== RÉSULTAT ===")
        print("Titre:", result["title"])
        print("Description:", result["description"])
        print("Classe prédite:", result["predicted_class"])

        if args.probas:
            print(f"Confiance: {result['confidence']:.4f}")
            print("Probabilités:")
            for c, p in sorted(result["probabilities"].items(), key=lambda x: x[1], reverse=True):
                bar = "█" * int(p * 20)
                print(f"  {c:15} {p:.4f} {bar}")

    # Mode fichier
    elif args.file:
        items = []
        with open(args.file, 'r', encoding="utf-8") as f:
            for line in f:
                try:
                    items.append(json.loads(line))
                except:
                    continue

        print(f"\nClassification de {len(items)} réclamations...")
        start = time.time()
        results = classifier.predict(items, return_probas=args.probas, temperature=args.temperature)
        elapsed = time.time() - start

        print(f"✓ Résultats en {elapsed:.2f}s ({len(items)/elapsed:.1f} items/sec)")

        for r in results:
            conf_str = f" ({r['confidence']:.2%})" if args.probas else ""
            print(f"  → {r['predicted_class']:15} | {r['title'][:40]}{conf_str}")

    # Mode interactif
    else:
        print("\nMODE INTERACTIF ONNX (entrer 'quit' pour sortir)")
        print("="*60 + "\n")
        while True:
            title = input("Titre : ").strip()
            if title.lower() == "quit":
                break
            description = input("Description : ").strip()
            if description.lower() == "quit":
                break

            start = time.time()
            result = classifier.predict_single(
                title, 
                description, 
                return_probas=args.probas,
                temperature=args.temperature
            )
            elapsed = time.time() - start

            print(f"\n→ Classe: {result['predicted_class']}")
            if args.probas:
                print(f"→ Confiance: {result['confidence']:.4f}")
            print(f"→ Temps: {elapsed*1000:.1f}ms\n")


if __name__ == "__main__":
    main()
