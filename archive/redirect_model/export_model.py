#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script d'export du modèle CamemBERT en ONNX et TorchScript.
Permet de déployer le modèle dans différents environnements de production.
"""

import os
import torch
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import argparse

def export_to_onnx(model_path: str, output_path: str = "saved_model/camembert_reclam/model.onnx"):
    """
    Exporte le modèle PyTorch vers le format ONNX.
    
    Args:
        model_path: Chemin vers le modèle PyTorch
        output_path: Chemin de sortie pour le fichier ONNX
    """
    print(f"Chargement du modèle depuis {model_path}")
    
    # Chargement du modèle et tokenizer
    tokenizer = CamembertTokenizer.from_pretrained(model_path)
    model = CamembertForSequenceClassification.from_pretrained(model_path)
    model.eval()
    
    # Création d'un exemple d'entrée
    dummy_text = "Problème de maintenance sur la machine"
    inputs = tokenizer(
        dummy_text,
        padding='max_length',
        truncation=True,
        max_length=256,
        return_tensors='pt'
    )
    
    # Noms des entrées et sorties
    input_names = ['input_ids', 'attention_mask']
    output_names = ['logits']
    
    # Axes dynamiques pour gérer différentes tailles de batch
    dynamic_axes = {
        'input_ids': {0: 'batch_size'},
        'attention_mask': {0: 'batch_size'},
        'logits': {0: 'batch_size'}
    }
    
    print(f"Export du modèle vers ONNX: {output_path}")
    
    # Export ONNX
    torch.onnx.export(
        model,
        (inputs['input_ids'], inputs['attention_mask']),
        output_path,
        input_names=input_names,
        output_names=output_names,
        dynamic_axes=dynamic_axes,
        opset_version=14,
        do_constant_folding=True,
    )
    
    print(f"✓ Modèle exporté avec succès vers {output_path}")
    print(f"  Taille du fichier: {os.path.getsize(output_path) / (1024*1024):.2f} MB")


def export_to_torchscript(model_path: str, output_path: str = "saved_model/camembert_reclam/model.pt"):
    """
    Exporte le modèle PyTorch vers TorchScript.
    
    Args:
        model_path: Chemin vers le modèle PyTorch
        output_path: Chemin de sortie pour le fichier TorchScript
    """
    print(f"Chargement du modèle depuis {model_path}")
    
    # Chargement du modèle et tokenizer
    tokenizer = CamembertTokenizer.from_pretrained(model_path)
    model = CamembertForSequenceClassification.from_pretrained(model_path)
    model.eval()
    
    # Création d'un exemple d'entrée
    dummy_text = "Problème de maintenance sur la machine"
    inputs = tokenizer(
        dummy_text,
        padding='max_length',
        truncation=True,
        max_length=256,
        return_tensors='pt'
    )
    
    print(f"Export du modèle vers TorchScript: {output_path}")
    
    # Traçage du modèle
    traced_model = torch.jit.trace(
        model,
        (inputs['input_ids'], inputs['attention_mask'])
    )
    
    # Sauvegarde
    traced_model.save(output_path)
    
    print(f"✓ Modèle exporté avec succès vers {output_path}")
    print(f"  Taille du fichier: {os.path.getsize(output_path) / (1024*1024):.2f} MB")


def test_onnx_model(onnx_path: str, model_path: str):
    """
    Teste le modèle ONNX exporté.
    
    Args:
        onnx_path: Chemin vers le fichier ONNX
        model_path: Chemin vers le modèle PyTorch (pour le tokenizer)
    """
    try:
        import onnxruntime as ort
    except ImportError:
        print("⚠ onnxruntime n'est pas installé. Installez-le avec: pip install onnxruntime")
        return
    
    print(f"\nTest du modèle ONNX: {onnx_path}")
    
    # Chargement du tokenizer
    tokenizer = CamembertTokenizer.from_pretrained(model_path)
    
    # Création d'une session ONNX
    session = ort.InferenceSession(onnx_path)
    
    # Texte de test
    test_text = "Le système informatique est en panne depuis ce matin"
    
    # Tokenization
    inputs = tokenizer(
        test_text,
        padding='max_length',
        truncation=True,
        max_length=256,
        return_tensors='np'
    )
    
    # Inférence
    outputs = session.run(
        None,
        {
            'input_ids': inputs['input_ids'],
            'attention_mask': inputs['attention_mask']
        }
    )
    
    # Affichage des résultats
    logits = outputs[0]
    predicted_class = logits.argmax(-1)[0]
    
    print(f"✓ Test réussi!")
    print(f"  Texte: {test_text}")
    print(f"  Classe prédite (ID): {predicted_class}")


def main():
    parser = argparse.ArgumentParser(description='Export du modèle CamemBERT')
    parser.add_argument(
        '--model_path',
        type=str,
        default='saved_model/camembert_reclam',
        help='Chemin vers le modèle PyTorch'
    )
    parser.add_argument(
        '--format',
        type=str,
        choices=['onnx', 'torchscript', 'both'],
        default='both',
        help='Format d\'export (onnx, torchscript ou both)'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default=None,
        help='Répertoire de sortie (par défaut: model_path)'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Tester le modèle ONNX après export'
    )
    
    args = parser.parse_args()
    
    # Détermination du répertoire de sortie
    if args.output_dir is None:
        output_dir = args.model_path
    else:
        output_dir = args.output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 60)
    print("EXPORT DU MODÈLE CAMEMBERT")
    print("=" * 60)
    
    # Export ONNX
    if args.format in ['onnx', 'both']:
        onnx_path = os.path.join(output_dir, 'model.onnx')
        export_to_onnx(args.model_path, onnx_path)
        
        if args.test:
            test_onnx_model(onnx_path, args.model_path)
    
    # Export TorchScript
    if args.format in ['torchscript', 'both']:
        torchscript_path = os.path.join(output_dir, 'model.pt')
        export_to_torchscript(args.model_path, torchscript_path)
    
    print("\n" + "=" * 60)
    print("EXPORT TERMINÉ")
    print("=" * 60)


if __name__ == "__main__":
    main()