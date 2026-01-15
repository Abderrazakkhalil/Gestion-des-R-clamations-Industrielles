#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script d'inférence pour le modèle CamemBERT fine-tuné.
Permet de prédire les classes de réclamations à partir d'un titre + description.
"""

import os
import json
import torch
from typing import List, Dict
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import argparse

class ReclamationClassifier:
    """Classificateur de réclamations basé sur CamemBERT fine-tuné."""

    def __init__(self, model_path: str = "saved_model/camembert_reclam"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Chargement du modèle depuis {model_path}")
        print(f"Device: {self.device}")

        self.tokenizer = CamembertTokenizer.from_pretrained(model_path)
        self.model = CamembertForSequenceClassification.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()

        metadata_path = os.path.join(model_path, 'metadata.json')
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
            self.max_length = self.metadata.get('max_length', 256)
        else:
            self.id2label = self.model.config.id2label
            self.max_length = 256

        print(f"Modèle chargé avec succès. Classes: {list(self.id2label.values())}")

    def _combine_text(self, title: str, description: str) -> str:
        """Combine proprement titre + description en une seule entrée pour le modèle."""
        # Keep preprocessing consistent with training: simple concat, lowercase, collapse spaces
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
        temperature: scaling factor for softmax (>1 spreads probas more, <1 concentrates on top class)
        """

        texts = [self._combine_text(it["title"], it["description"]) for it in items]

        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )

        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            # Apply temperature scaling to softmax for calibrated confidence
            probas = torch.softmax(logits / temperature, dim=-1)
            predicted = torch.argmax(logits, dim=-1)

        results = []
        for i, item in enumerate(items):
            class_id = predicted[i].item()
            label = self.id2label[class_id]

            r = {
                "title": item["title"],
                "description": item["description"],
                "predicted_class": label,
                "class_id": class_id
            }

            if return_probas:
                r["confidence"] = probas[i][class_id].item()
                r["probabilities"] = {
                    self.id2label[j]: probas[i][j].item()
                    for j in range(len(self.id2label))
                }

            results.append(r)

        return results

    def predict_single(self, title: str, description: str, return_probas: bool = False, temperature: float = 1.0):
        return self.predict([{"title": title, "description": description}], return_probas, temperature)[0]


def main():
    parser = argparse.ArgumentParser(description='Classificateur titre + description')

    parser.add_argument("--model_path", type=str, default="saved_model/camembert_reclam")
    parser.add_argument("--title", type=str, help="Titre de la réclamation")
    parser.add_argument("--description", type=str, help="Description de la réclamation")
    parser.add_argument("--file", type=str, help="Fichier JSONL: {title:..., description:...}")
    parser.add_argument("--probas", action="store_true")
    parser.add_argument("--temperature", type=float, default=1.0, help="Temperature for softmax scaling (>1: more uniform, <1: more confident)")

    args = parser.parse_args()

    classifier = ReclamationClassifier(args.model_path)

    # Mode prédiction simple
    if args.title and args.description:
        result = classifier.predict_single(args.title, args.description, return_probas=args.probas, temperature=args.temperature)

        print("\n=== RÉSULTAT ===")
        print("Titre:", result["title"])
        print("Description:", result["description"])
        print("Classe prédite:", result["predicted_class"])

        if args.probas:
            print(f"Confiance: {result['confidence']:.4f}")
            for c, p in sorted(result["probabilities"].items(), key=lambda x: x[1], reverse=True):
                print(f"  {c}: {p:.4f}")

    # Mode fichier
    elif args.file:
        items = []
        with open(args.file, 'r', encoding="utf-8") as f:
            for line in f:
                try:
                    items.append(json.loads(line))
                except:
                    continue

        results = classifier.predict(items, return_probas=args.probas, temperature=args.temperature)

        print(f"\nClassification de {len(results)} réclamations")

        for r in results:
            print(f"\n→ {r['predicted_class']} (Titre: {r['title'][:50]})")

    # Mode interactif
    else:
        print("\nMODE INTERACTIF (entrer 'quit' pour sortir)\n")
        while True:
            title = input("Titre : ").strip()
            if title.lower() == "quit":
                break
            description = input("Description : ").strip()
            if description.lower() == "quit":
                break

            result = classifier.predict_single(title, description, return_probas=args.probas, temperature=args.temperature)

            print("\n→ Classe prédite:", result["predicted_class"])
            if args.probas:
                print("→ Confiance:", result["confidence"])


if __name__ == "__main__":
    main()
