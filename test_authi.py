#!/usr/bin/env python3
"""
Test script for Authi 1.0 model
Verifies that all components work correctly with the dataset
"""

import sys
import os
from authi_model import Authi10Model, ClinicalBERTProcessor, AuthiDataset

def test_clinical_bert():
    """Test ClinicalBERT processor"""
    print("Testing ClinicalBERT processor...")
    try:
        processor = ClinicalBERTProcessor()
        test_notes = "Patient has acute weakness and paralysis"
        keywords = processor.extract_keywords(test_notes)
        print(f"✓ ClinicalBERT processor working. Extracted keywords: {keywords}")
        return True
    except Exception as e:
        print(f"✗ ClinicalBERT processor failed: {e}")
        return False

def test_dataset_loading():
    """Test dataset loading"""
    print("Testing dataset loading...")
    try:
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        if not os.path.exists(dataset_path):
            print(f"✗ Dataset file not found: {dataset_path}")
            return False
        
        dataset = AuthiDataset(dataset_path)
        print(f"✓ Dataset loaded successfully. Total records: {len(dataset.data)}")
        print(f"  ICD-10 codes: {len(dataset.icd10_index)}")
        print(f"  PMB codes: {len(dataset.pmb_index)}")
        return True
    except Exception as e:
        print(f"✗ Dataset loading failed: {e}")
        return False

def test_keyword_search():
    """Test keyword search functionality"""
    print("Testing keyword search...")
    try:
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        dataset = AuthiDataset(dataset_path)
        
        test_keywords = ["weakness", "paralysis", "acute"]
        matches = dataset.search_by_keywords(test_keywords)
        
        print(f"✓ Keyword search working. Found {len(matches)} matches")
        if matches:
            print(f"  Top match: {matches[0]['icd10_code']} - {matches[0]['icd10_description']}")
        
        return True
    except Exception as e:
        print(f"✗ Keyword search failed: {e}")
        return False

def test_pmb_compliance():
    """Test PMB compliance functionality"""
    print("Testing PMB compliance...")
    try:
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        dataset = AuthiDataset(dataset_path)
        
        # Test with a known ICD-10 code from the dataset
        test_icd10 = "G61.0"  # Guillain-Barré syndrome
        compliance = dataset.get_pmb_compliance(test_icd10)
        
        if compliance:
            print(f"✓ PMB compliance working for {test_icd10}")
            print(f"  PMB Code: {compliance.pmb_code}")
            print(f"  Treatment Components: {compliance.treatment_components}")
        else:
            print(f"✗ No PMB compliance found for {test_icd10}")
            return False
        
        return True
    except Exception as e:
        print(f"✗ PMB compliance failed: {e}")
        return False

def test_full_workflow():
    """Test the complete Authi 1.0 workflow"""
    print("Testing complete Authi 1.0 workflow...")
    try:
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        authi = Authi10Model(dataset_path)
        
        test_notes = """
        Patient presents with acute onset of generalized weakness, loss of deep tendon reflexes, 
        and progressive ascending paralysis. Symptoms began 2 weeks ago with tingling in the feet 
        and have progressed to involve upper extremities. Clinical presentation consistent with 
        acute inflammatory polyneuropathy.
        """
        
        results = authi.process_clinical_notes(test_notes)
        
        if results['workflow_status'] == 'completed':
            print(f"✓ Full workflow working")
            print(f"  Extracted keywords: {len(results['extracted_keywords'])}")
            print(f"  ICD-10 matches: {len(results['icd10_matches'])}")
            print(f"  Workflow status: {results['workflow_status']}")
        else:
            print(f"✗ Workflow failed: {results.get('error', 'Unknown error')}")
            return False
        
        return True
    except Exception as e:
        print(f"✗ Full workflow failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("Authi 1.0 Model Testing")
    print("=" * 60)
    
    tests = [
        ("ClinicalBERT Processor", test_clinical_bert),
        ("Dataset Loading", test_dataset_loading),
        ("Keyword Search", test_keyword_search),
        ("PMB Compliance", test_pmb_compliance),
        ("Full Workflow", test_full_workflow)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        if test_func():
            passed += 1
        print()
    
    print("=" * 60)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Authi 1.0 is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
