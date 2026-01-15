#!/usr/bin/env python3
"""Quick validation test for production wrapper."""

from inference_production import ReclamationClassifierProduction

print("\n" + "="*60)
print("PRODUCTION WRAPPER VALIDATION TEST")
print("="*60 + "\n")

try:
    print("1. Initializing classifier...")
    classifier = ReclamationClassifierProduction()
    print("   ✓ Classifier loaded\n")
    
    print("2. Single prediction test...")
    result = classifier.predict_single(
        title="Test panne",
        description="Test description pour validation",
        temperature=0.5
    )
    print(f"   ✓ Classe: {result['predicted_class']}")
    print(f"   ✓ Confiance: {result['confidence']:.2%}\n")
    
    print("3. Batch processing test...")
    items = [
        {"title": "Test 1", "description": "Description 1"},
        {"title": "Test 2", "description": "Description 2"},
    ]
    results = classifier.predict_batch(items, temperature=0.5)
    print(f"   ✓ Processed {len(results)} items\n")
    
    print("4. Timing test...")
    result = classifier.predict_single(
        title="Timing test",
        description="Another test",
        temperature=0.5,
        return_timing=True
    )
    print(f"   ✓ Inference time: {result['inference_time_ms']:.2f}ms\n")
    
    print("="*60)
    print("✅ ALL TESTS PASSED - Production wrapper is ready!")
    print("="*60 + "\n")
    
except Exception as e:
    print(f"\n❌ TEST FAILED: {str(e)}\n")
    import traceback
    traceback.print_exc()
