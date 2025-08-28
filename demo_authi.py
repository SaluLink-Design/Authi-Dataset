#!/usr/bin/env python3
"""
Demo script for Authi 1.0 model
Shows the model structure and capabilities without requiring heavy dependencies
"""

import pandas as pd
import re
from typing import List, Dict

class SimpleAuthiDemo:
    """Simplified demo of Authi 1.0 functionality"""
    
    def __init__(self, dataset_path: str):
        """Initialize with dataset"""
        self.dataset_path = dataset_path
        self.data = None
        self._load_dataset()
    
    def _load_dataset(self):
        """Load the dataset"""
        try:
            self.data = pd.read_csv(self.dataset_path)
            print(f"✓ Dataset loaded: {len(self.data)} records")
            
            # Show sample data
            print("\nSample dataset entries:")
            print(self.data.head(3).to_string())
            
        except Exception as e:
            print(f"✗ Error loading dataset: {e}")
            raise
    
    def extract_keywords_simple(self, clinical_notes: str) -> List[str]:
        """Simple keyword extraction using pattern matching"""
        # Medical terminology patterns
        medical_patterns = [
            r'\b(weakness|paralysis|numbness|tingling|pain|swelling|fever|chills)\b',
            r'\b(cough|breathing|chest|headache|dizziness|nausea|vomiting)\b',
            r'\b(acute|chronic|severe|mild|moderate|progressive|sudden|gradual)\b',
            r'\b(poliomyelitis|guillain|barré|parkinson|dystonia|tremor|tumor|cancer)\b'
        ]
        
        keywords = []
        notes_lower = clinical_notes.lower()
        
        for pattern in medical_patterns:
            matches = re.findall(pattern, notes_lower, re.IGNORECASE)
            keywords.extend(matches)
        
        return list(set(keywords))
    
    def search_dataset(self, keywords: List[str]) -> List[Dict]:
        """Search dataset by keywords"""
        matches = []
        
        for keyword in keywords:
            # Search in ICD-10 and PMB descriptions
            keyword_matches = self.data[
                self.data['ICD10 Description'].str.contains(keyword, case=False, na=False) |
                self.data['PMB Description'].str.contains(keyword, case=False, na=False)
            ]
            
            for _, row in keyword_matches.iterrows():
                match = {
                    'icd10_code': row['ICD10 Code'],
                    'icd10_description': row['ICD10 Description'],
                    'pmb_code': row['PMB Code'],
                    'pmb_description': row['PMB Description'],
                    'treatment_components': self._parse_treatment_components(row['Treatment Component']),
                    'keyword': keyword
                }
                matches.append(match)
        
        # Remove duplicates and rank
        unique_matches = self._deduplicate_matches(matches)
        ranked_matches = self._rank_matches(unique_matches, keywords)
        
        return ranked_matches[:5]
    
    def _parse_treatment_components(self, treatment_str: str) -> List[str]:
        """Parse treatment components"""
        if pd.isna(treatment_str):
            return []
        
        components = [comp.strip() for comp in str(treatment_str).split(';')]
        return [comp for comp in components if comp]
    
    def _deduplicate_matches(self, matches: List[Dict]) -> List[Dict]:
        """Remove duplicate matches"""
        seen = set()
        unique_matches = []
        
        for match in matches:
            key = f"{match['icd10_code']}_{match['pmb_code']}"
            if key not in seen:
                seen.add(key)
                unique_matches.append(match)
        
        return unique_matches
    
    def _rank_matches(self, matches: List[Dict], keywords: List[str]) -> List[Dict]:
        """Rank matches by relevance"""
        for match in matches:
            score = 0
            for keyword in keywords:
                if keyword.lower() in match['icd10_description'].lower():
                    score += 2
                if keyword.lower() in match['pmb_description'].lower():
                    score += 1
            
            match['relevance_score'] = score
        
        matches.sort(key=lambda x: x['relevance_score'], reverse=True)
        return matches
    
    def get_pmb_compliance(self, icd10_code: str) -> Dict:
        """Get PMB compliance information"""
        matches = self.data[self.data['ICD10 Code'] == icd10_code]
        
        if len(matches) > 0:
            row = matches.iloc[0]
            return {
                'pmb_code': row['PMB Code'],
                'pmb_description': row['PMB Description'],
                'icd10_code': row['ICD10 Code'],
                'treatment_components': self._parse_treatment_components(row['Treatment Component']),
                'required_documentation': self._get_required_documentation(row['Treatment Component'])
            }
        
        return None
    
    def _get_required_documentation(self, treatment_components: str) -> List[str]:
        """Get required documentation based on treatments"""
        components = self._parse_treatment_components(treatment_components)
        documentation_map = {
            'ventilation': ['ICU chart', 'Ventilator logs', 'Respiratory assessment'],
            'plasmapheresis': ['Lab results', 'Procedure notes', 'Treatment records'],
            'medical management': ['Medication charts', 'Treatment plans', 'Progress notes'],
            'surgical management': ['Operative reports', 'Surgical notes', 'Post-op records'],
            'radiation therapy': ['Radiation treatment plans', 'Dosimetry reports', 'Treatment records'],
            'chemotherapy': ['Chemotherapy protocols', 'Drug administration records', 'Lab results']
        }
        
        required_docs = []
        for component in components:
            component_lower = component.lower()
            for key, docs in documentation_map.items():
                if key in component_lower:
                    required_docs.extend(docs)
        
        return list(set(required_docs))
    
    def demo_workflow(self):
        """Demonstrate the complete workflow"""
        print("\n" + "="*80)
        print("AUTHI 1.0 WORKFLOW DEMONSTRATION")
        print("="*80)
        
        # Example clinical notes
        clinical_notes = """
        Patient presents with acute onset of generalized weakness, loss of deep tendon reflexes, 
        and progressive ascending paralysis. Symptoms began 2 weeks ago with tingling in the feet 
        and have progressed to involve upper extremities. No recent infections or vaccinations. 
        Clinical presentation consistent with acute inflammatory polyneuropathy.
        """
        
        print("\n1. INPUT STAGE - Clinical Notes:")
        print(clinical_notes.strip())
        
        print("\n2. NLP PROCESSING - Keyword Extraction:")
        keywords = self.extract_keywords_simple(clinical_notes)
        print(f"Extracted keywords: {', '.join(keywords)}")
        
        print("\n3. ICD-10 CODE MATCHING - Dataset Search:")
        matches = self.search_dataset(keywords)
        print(f"Found {len(matches)} ICD-10 matches:")
        
        for i, match in enumerate(matches[:3], 1):
            print(f"\n   {i}. {match['icd10_code']} - {match['icd10_description']}")
            print(f"      PMB Code: {match['pmb_code']}")
            print(f"      Treatment: {', '.join(match['treatment_components'])}")
            print(f"      Relevance Score: {match['relevance_score']}")
        
        if matches:
            print("\n4. PMB COMPLIANCE - Treatment Components:")
            top_match = matches[0]
            compliance = self.get_pmb_compliance(top_match['icd10_code'])
            
            if compliance:
                print(f"   ICD-10: {compliance['icd10_code']}")
                print(f"   PMB Code: {compliance['pmb_code']}")
                print(f"   PMB Description: {compliance['pmb_description']}")
                print(f"   Treatment Components: {', '.join(compliance['treatment_components'])}")
                print(f"   Required Documentation: {', '.join(compliance['required_documentation'])}")
        
        print("\n5. WORKFLOW COMPLETION:")
        print("   ✓ Clinical notes processed")
        print("   ✓ Keywords extracted")
        print("   ✓ ICD-10 codes matched")
        print("   ✓ PMB codes paired")
        print("   ✓ Treatment components identified")
        print("   ✓ Documentation requirements mapped")
        
        print("\n" + "="*80)
        print("Authi 1.0 workflow demonstration completed successfully!")
        print("="*80)

def main():
    """Main demo function"""
    try:
        # Initialize demo
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        demo = SimpleAuthiDemo(dataset_path)
        
        # Run workflow demonstration
        demo.demo_workflow()
        
    except Exception as e:
        print(f"Demo failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
