#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Production-ready inference wrapper with caching and batch processing.
Designed for high-performance applications.

Features:
- Model caching (load once, use many times)
- Batch processing for throughput
- Temperature scaling for confidence calibration
- Comprehensive timing metrics
- JSON input/output

Usage:
    from inference_production import ReclamationClassifierProduction
    
    classifier = ReclamationClassifierProduction()
    result = classifier.predict_single(
        title="Panne serveur",
        description="NAS ne répond plus",
        temperature=0.5
    )
    print(f"Classe: {result['predicted_class']}")
    print(f"Confiance: {result['confidence']:.2%}")
"""

import os
import json
import torch
import numpy as np
from typing import List, Dict, Optional, Tuple
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import time
from functools import lru_cache

# Configuration globale
DEFAULT_BATCH_SIZE = 32
DEFAULT_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DEFAULT_TEMPERATURE = 0.5


class ReclamationClassifierProduction:
    """Classificateur production-ready avec cache et batch processing."""
    
    # Cache de modèle au niveau classe
    _model_cache: Dict = {}
    
    def __init__(
        self,
        model_path: str = "saved_model/camembert_reclam",
        device: Optional[str] = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
        use_cache: bool = True
    ):
        """
        Args:
            model_path: Chemin vers le répertoire du modèle
            device: 'cuda' ou 'cpu' (auto-détection par défaut)
            batch_size: Taille des batches pour traitement
            use_cache: Mettre en cache le modèle entre instances
        """
        self.model_path = model_path
        self.device = device or DEFAULT_DEVICE
        self.batch_size = batch_size
        self.use_cache = use_cache
        
        # Chargement ou cache
        cache_key = f"{model_path}_{self.device}"
        
        if use_cache and cache_key in self._model_cache:
            print(f"✓ Modèle chargé depuis cache")
            self.tokenizer, self.model, self.metadata = self._model_cache[cache_key]
        else:
            print(f"Chargement du modèle depuis {model_path}")
            self.tokenizer = CamembertTokenizer.from_pretrained(model_path)
            self.model = CamembertForSequenceClassification.from_pretrained(model_path)
            
            # Chargement métadonnées
            metadata_path = os.path.join(model_path, 'metadata.json')
            with open(metadata_path, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            
            if use_cache:
                self._model_cache[cache_key] = (self.tokenizer, self.model, self.metadata)
        
        # Préparation du modèle
        self.model.to(self.device)
        self.model.eval()
        
        # Métadonnées
        self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
        self.max_length = self.metadata.get('max_length', 256)
        
        print(f"✓ Device: {self.device}")
        print(f"✓ Classes: {list(self.id2label.values())}")

    def _combine_text(self, title: str, description: str) -> str:
        """Prétraitement identique à l'entraînement."""
        text = f"{title or ''} {description or ''}"
        text = str(text).lower()
        text = ' '.join(text.split())
        return text

    def predict_single(
        self,
        title: str,
        description: str,
        temperature: float = DEFAULT_TEMPERATURE,
        return_timing: bool = False
    ) -> Dict:
        """
        Prédiction pour une seule réclamation.
        
        Returns:
            Dict avec keys: title, description, predicted_class, class_id, confidence, probabilities
            Si return_timing=True: + inference_time_ms
        """
        start = time.time()
        results = self.predict_batch(
            [{"title": title, "description": description}],
            temperature=temperature
        )
        elapsed = (time.time() - start) * 1000
        
        result = results[0]
        if return_timing:
            result["inference_time_ms"] = round(elapsed, 2)
        return result

    def predict_batch(
        self,
        items: List[Dict],
        temperature: float = DEFAULT_TEMPERATURE,
        return_timing: bool = False
    ) -> Tuple[List[Dict], Optional[Dict]]:
        """
        Prédiction batch (optimisé pour performance).
        
        Args:
            items: List de {"title": "...", "description": "..."}
            temperature: Facteur d'échelle softmax
            return_timing: Si True, retourne (results, timing_dict)
        
        Returns:
            List of prediction dicts (ou tuple avec timing si return_timing=True)
        """
        start = time.time()
        texts = [self._combine_text(it["title"], it["description"]) for it in items]
        
        # Tokenization
        tokenize_start = time.time()
        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )
        tokenize_time = time.time() - tokenize_start
        
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Inférence
        infer_start = time.time()
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probas = torch.softmax(logits / temperature, dim=-1)
            predicted = torch.argmax(logits, dim=-1)
        infer_time = time.time() - infer_start
        
        # Post-processing
        results = []
        for i, item in enumerate(items):
            class_id = predicted[i].item()
            label = self.id2label[class_id]
            confidence = probas[i][class_id].item()
            
            results.append({
                "title": item["title"],
                "description": item["description"],
                "predicted_class": label,
                "class_id": class_id,
                "confidence": confidence,
                "probabilities": {
                    self.id2label[j]: float(probas[i][j])
                    for j in range(len(self.id2label))
                }
            })
        
        total_time = time.time() - start
        
        if return_timing:
            timing = {
                "total_ms": round(total_time * 1000, 2),
                "tokenize_ms": round(tokenize_time * 1000, 2),
                "inference_ms": round(infer_time * 1000, 2),
                "samples": len(items),
                "throughput": round(len(items) / total_time, 1)
            }
            return results, timing
        
        return results

    def predict_from_file(
        self,
        jsonl_file: str,
        output_file: Optional[str] = None,
        temperature: float = DEFAULT_TEMPERATURE
    ) -> Tuple[List[Dict], Dict]:
        """
        Traiter un fichier JSONL complet (batch processing).
        
        Args:
            jsonl_file: Chemin vers fichier JSONL (chaque ligne: {"title":"...", "description":"..."})
            output_file: Si spécifié, sauvegarder les résultats
            temperature: Temperature scaling
        
        Returns:
            (results_list, summary_dict)
        """
        items = []
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    items.append(json.loads(line))
                except:
                    continue
        
        if not items:
            raise ValueError(f"Aucun item valide trouvé dans {jsonl_file}")
        
        print(f"Traitement de {len(items)} items...")
        start = time.time()
        
        all_results = []
        for i in range(0, len(items), self.batch_size):
            chunk = items[i:i + self.batch_size]
            results = self.predict_batch(chunk, temperature=temperature)
            all_results.extend(results)
        
        total_time = time.time() - start
        
        # Sauvegarde si demandé
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                for result in all_results:
                    f.write(json.dumps(result, ensure_ascii=False) + '\n')
            print(f"✓ Résultats sauvegardés dans {output_file}")
        
        summary = {
            "total_items": len(all_results),
            "processing_time_ms": round(total_time * 1000, 2),
            "throughput": round(len(all_results) / total_time, 1),
            "batch_size": self.batch_size
        }
        
        return all_results, summary

    @staticmethod
    def clear_cache():
        """Vider le cache du modèle."""
        ReclamationClassifierProduction._model_cache.clear()
        print("✓ Cache vidé")

    @staticmethod
    def get_cache_info() -> Dict:
        """Informations sur le cache."""
        return {
            "cached_models": len(ReclamationClassifierProduction._model_cache),
            "cache_keys": list(ReclamationClassifierProduction._model_cache.keys())
        }


# ============================================================================
# CLI pour test rapide
# ============================================================================

if __name__ == "__main__":
    import sys
    
    classifier = ReclamationClassifierProduction()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--benchmark":
            print("\n" + "="*60)
            print("BENCHMARK")
            print("="*60)
            
            test_items = [
                {
                    "title": f"Test {i}",
                    "description": "Ceci est un test de description pour la classification"
                }
                for i in range(100)
            ]
            
            results, timing = classifier.predict_batch(test_items, return_timing=True)
            print(f"Total: {timing['total_ms']}ms")
            print(f"Tokenize: {timing['tokenize_ms']}ms")
            print(f"Inference: {timing['inference_ms']}ms")
            print(f"Throughput: {timing['throughput']} items/sec")
            print("="*60)
        
        elif sys.argv[1] == "--test":
            print("\n" + "="*60)
            print("TEST RAPIDE")
            print("="*60)
            
            result = classifier.predict_single(
                title="Panne serveur",
                description="Le serveur NAS ne répond plus depuis ce matin",
                return_timing=True
            )
            
            print(f"Classe: {result['predicted_class']}")
            print(f"Confiance: {result['confidence']:.2%}")
            print(f"Temps: {result['inference_time_ms']:.2f}ms")
            print("="*60)
