#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Export CamemBERT model to ONNX format for ultra-fast inference.

Usage:
    python export_onnx.py --model_path saved_model/camembert_reclam
"""

import os
import torch
import argparse
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def export_to_onnx(model_path: str, output_path: str = None):
    """
    Export PyTorch model to ONNX format.
    
    Args:
        model_path: Path to the model directory
        output_path: Output ONNX path (default: model_path/model.onnx)
    """
    if output_path is None:
        output_path = os.path.join(model_path, "model.onnx")
    
    logger.info(f"Loading model from {model_path}")
    
    # Load model and tokenizer
    tokenizer = CamembertTokenizer.from_pretrained(model_path)
    model = CamembertForSequenceClassification.from_pretrained(model_path)
    model.eval()
    
    # Create dummy input
    dummy_text = "Problème de maintenance sur la machine"
    inputs = tokenizer(
        dummy_text,
        padding='max_length',
        truncation=True,
        max_length=256,
        return_tensors='pt'
    )
    
    # Export to ONNX
    logger.info(f"Exporting to ONNX: {output_path}")
    
    torch.onnx.export(
        model,
        (inputs['input_ids'], inputs['attention_mask']),
        output_path,
        input_names=['input_ids', 'attention_mask'],
        output_names=['logits'],
        dynamic_axes={
            'input_ids': {0: 'batch_size'},
            'attention_mask': {0: 'batch_size'},
            'logits': {0: 'batch_size'}
        },
        opset_version=14,
        do_constant_folding=True,
        verbose=False
    )
    
    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    logger.info(f"✅ ONNX export successful!")
    logger.info(f"   Output: {output_path}")
    logger.info(f"   Size: {file_size_mb:.2f} MB")
    
    return output_path


def main():
    parser = argparse.ArgumentParser(description='Export model to ONNX')
    parser.add_argument('--model_path', type=str, default='saved_model/camembert_reclam',
                       help='Path to model directory')
    parser.add_argument('--output', type=str, default=None,
                       help='Output ONNX path (default: model_path/model.onnx)')
    
    args = parser.parse_args()
    
    export_to_onnx(args.model_path, args.output)


if __name__ == "__main__":
    main()
