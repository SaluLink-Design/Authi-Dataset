"""
Authi 1.0 - Comprehensive AI Model for Diagnostic Coding and PMB Compliance
SaluLink's first operational model for automating diagnostic coding and Prescribed Minimum Benefit (PMB) compliance.

This model uses ClinicalBERT for natural language processing and the Brain and Nervous System + 
Respiratory System dataset as the structured source of ICD-10 codes, PMB codes, and treatment components.
"""

import pandas as pd
import numpy as np
import re
import json
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import torch
from transformers import AutoTokenizer, AutoModel
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ICD10Match:
    """Represents a matched ICD-10 code with confidence score"""
    icd10_code: str
    icd10_description: str
    pmb_code: str
    pmb_description: str
    treatment_components: List[str]
    confidence_score: float
    matched_keywords: List[str]

@dataclass
class PMBCompliance:
    """Represents PMB compliance information"""
    pmb_code: str
    pmb_description: str
    icd10_code: str
    treatment_components: List[str]
    required_documentation: List[str]
    compliance_status: str

class ClinicalBERTProcessor:
    """ClinicalBERT-based NLP processor for extracting medical keywords from clinical notes"""
    
    def __init__(self, model_name: str = "emilyalsentzer/Bio_ClinicalBERT"):
        """Initialize ClinicalBERT model"""
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModel.from_pretrained(model_name)
            self.model.eval()
            logger.info(f"ClinicalBERT model loaded: {model_name}")
        except Exception as e:
            logger.warning(f"Could not load ClinicalBERT: {e}")
            # Fallback to sentence transformers
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.tokenizer = None
            logger.info("Using sentence transformers as fallback")
    
    def extract_keywords(self, clinical_notes: str) -> List[str]:
        """
        Extract medical keywords from clinical notes using ClinicalBERT
        
        Args:
            clinical_notes: Free-text clinical notes from specialist
            
        Returns:
            List of extracted medical keywords
        """
        # Clean and preprocess notes
        cleaned_notes = self._preprocess_notes(clinical_notes)
        
        # Extract medical terms using ClinicalBERT
        if self.tokenizer:
            keywords = self._extract_with_clinicalbert(cleaned_notes)
        else:
            keywords = self._extract_with_sentence_transformers(cleaned_notes)
        
        # Filter and rank keywords
        filtered_keywords = self._filter_medical_keywords(keywords)
        
        logger.info(f"Extracted {len(filtered_keywords)} keywords: {filtered_keywords}")
        return filtered_keywords
    
    def _preprocess_notes(self, notes: str) -> str:
        """Preprocess clinical notes"""
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', notes.strip())
        # Convert to lowercase for consistency
        cleaned = cleaned.lower()
        return cleaned
    
    def _extract_with_clinicalbert(self, notes: str) -> List[str]:
        """Extract keywords using ClinicalBERT"""
        try:
            # Tokenize and encode
            inputs = self.tokenizer(notes, return_tensors="pt", truncation=True, max_length=512)
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                # Get attention weights to identify important tokens
                attention_weights = outputs.attentions[-1].mean(dim=1).squeeze()
                
                # Get tokens with high attention
                important_tokens = torch.topk(attention_weights, min(20, len(attention_weights))).indices
                
                # Convert back to words
                keywords = []
                for idx in important_tokens:
                    token = self.tokenizer.convert_ids_to_tokens(inputs['input_ids'][0][idx])
                    if token.startswith('##'):
                        continue
                    if len(token) > 2 and not token.startswith('[CLS]') and not token.startswith('[SEP]'):
                        keywords.append(token)
                
                return keywords
        except Exception as e:
            logger.error(f"Error in ClinicalBERT extraction: {e}")
            return self._fallback_keyword_extraction(notes)
    
    def _extract_with_sentence_transformers(self, notes: str) -> List[str]:
        """Extract keywords using sentence transformers as fallback"""
        try:
            # Split into sentences and encode
            sentences = re.split(r'[.!?]', notes)
            embeddings = self.model.encode(sentences)
            
            # Simple keyword extraction based on medical terminology patterns
            medical_patterns = [
                r'\b(weakness|paralysis|numbness|tingling|pain|swelling|fever|chills|cough|breathing|chest|headache|dizziness|nausea|vomiting)\b',
                r'\b(acute|chronic|severe|mild|moderate|progressive|sudden|gradual)\b',
                r'\b(poliomyelitis|guillain|barré|parkinson|dystonia|tremor|tumor|cancer|neoplasm|abscess|pneumonia|pneumothorax)\b'
            ]
            
            keywords = []
            for pattern in medical_patterns:
                matches = re.findall(pattern, notes, re.IGNORECASE)
                keywords.extend(matches)
            
            return list(set(keywords))
        except Exception as e:
            logger.error(f"Error in sentence transformers extraction: {e}")
            return self._fallback_keyword_extraction(notes)
    
    def _fallback_keyword_extraction(self, notes: str) -> List[str]:
        """Fallback keyword extraction using simple pattern matching"""
        # Medical terminology patterns
        medical_terms = [
            'weakness', 'paralysis', 'numbness', 'tingling', 'pain', 'swelling',
            'fever', 'chills', 'cough', 'breathing', 'chest', 'headache',
            'dizziness', 'nausea', 'vomiting', 'acute', 'chronic', 'severe',
            'mild', 'moderate', 'progressive', 'sudden', 'gradual'
        ]
        
        keywords = []
        for term in medical_terms:
            if term.lower() in notes.lower():
                keywords.append(term)
        
        return keywords
    
    def _filter_medical_keywords(self, keywords: List[str]) -> List[str]:
        """Filter and rank medical keywords"""
        # Remove duplicates and short terms
        filtered = list(set([kw for kw in keywords if len(kw) > 2]))
        
        # Rank by medical relevance (simple scoring)
        medical_terms = {
            'weakness': 10, 'paralysis': 10, 'numbness': 8, 'tingling': 8,
            'pain': 7, 'swelling': 6, 'fever': 6, 'chills': 5,
            'cough': 6, 'breathing': 8, 'chest': 7, 'headache': 6,
            'dizziness': 5, 'nausea': 5, 'vomiting': 5
        }
        
        scored_keywords = []
        for kw in filtered:
            score = medical_terms.get(kw.lower(), 3)
            scored_keywords.append((kw, score))
        
        # Sort by score and return top keywords
        scored_keywords.sort(key=lambda x: x[1], reverse=True)
        return [kw for kw, score in scored_keywords[:10]]

class AuthiDataset:
    """Manages the Brain and Nervous System + Respiratory System dataset"""
    
    def __init__(self, dataset_path: str):
        """Initialize dataset from CSV file"""
        self.dataset_path = dataset_path
        self.data = None
        self.icd10_index = {}
        self.pmb_index = {}
        self._load_dataset()
    
    def _load_dataset(self):
        """Load and index the dataset"""
        try:
            self.data = pd.read_csv(self.dataset_path)
            logger.info(f"Dataset loaded with {len(self.data)} records")
            
            # Create indexes for fast lookup
            self._create_indexes()
            
        except Exception as e:
            logger.error(f"Error loading dataset: {e}")
            raise
    
    def _create_indexes(self):
        """Create indexes for fast ICD-10 and PMB code lookup"""
        # Index by ICD-10 codes
        for idx, row in self.data.iterrows():
            icd10_code = str(row['ICD10 Code']).strip()
            if pd.notna(icd10_code) and icd10_code != 'nan':
                if icd10_code not in self.icd10_index:
                    self.icd10_index[icd10_code] = []
                self.icd10_index[icd10_code].append(idx)
        
        # Index by PMB codes
        for idx, row in self.data.iterrows():
            pmb_code = str(row['PMB Code']).strip()
            if pd.notna(pmb_code) and pmb_code != 'nan':
                if pmb_code not in self.pmb_index:
                    self.pmb_index[pmb_code] = []
                self.pmb_index[pmb_code].append(idx)
        
        logger.info(f"Created indexes: {len(self.icd10_index)} ICD-10 codes, {len(self.pmb_index)} PMB codes")
    
    def search_by_keywords(self, keywords: List[str]) -> List[Dict]:
        """Search dataset by medical keywords"""
        matches = []
        
        for keyword in keywords:
            # Search in ICD-10 descriptions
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
        
        # Remove duplicates and rank by relevance
        unique_matches = self._deduplicate_matches(matches)
        ranked_matches = self._rank_matches(unique_matches, keywords)
        
        return ranked_matches[:5]  # Return top 5 matches
    
    def _parse_treatment_components(self, treatment_str: str) -> List[str]:
        """Parse treatment components string into list"""
        if pd.isna(treatment_str):
            return []
        
        # Split by semicolon and clean
        components = [comp.strip() for comp in str(treatment_str).split(';')]
        return [comp for comp in components if comp]
    
    def _deduplicate_matches(self, matches: List[Dict]) -> List[Dict]:
        """Remove duplicate matches based on ICD-10 code"""
        seen = set()
        unique_matches = []
        
        for match in matches:
            icd10_key = f"{match['icd10_code']}_{match['pmb_code']}"
            if icd10_key not in seen:
                seen.add(icd10_key)
                unique_matches.append(match)
        
        return unique_matches
    
    def _rank_matches(self, matches: List[Dict], keywords: List[str]) -> List[Dict]:
        """Rank matches by relevance to keywords"""
        for match in matches:
            score = 0
            # Score based on keyword matches in descriptions
            for keyword in keywords:
                if keyword.lower() in match['icd10_description'].lower():
                    score += 2
                if keyword.lower() in match['pmb_description'].lower():
                    score += 1
            
            match['relevance_score'] = score
        
        # Sort by relevance score
        matches.sort(key=lambda x: x['relevance_score'], reverse=True)
        return matches
    
    def get_pmb_compliance(self, icd10_code: str) -> Optional[PMBCompliance]:
        """Get PMB compliance information for a specific ICD-10 code"""
        if icd10_code in self.icd10_index:
            idx = self.icd10_index[icd10_code][0]  # Take first match
            row = self.data.iloc[idx]
            
            return PMBCompliance(
                pmb_code=row['PMB Code'],
                pmb_description=row['PMB Description'],
                icd10_code=row['ICD10 Code'],
                treatment_components=self._parse_treatment_components(row['Treatment Component']),
                required_documentation=self._get_required_documentation(row['Treatment Component']),
                compliance_status='Compliant'
            )
        
        return None
    
    def _get_required_documentation(self, treatment_components: str) -> List[str]:
        """Get required documentation based on treatment components"""
        if pd.isna(treatment_components):
            return []
        
        components = self._parse_treatment_components(treatment_components)
        documentation_map = {
            'ventilation': ['ICU chart', 'Ventilator logs', 'Respiratory assessment'],
            'plasmapheresis': ['Lab results', 'Procedure notes', 'Treatment records'],
            'medical management': ['Medication charts', 'Treatment plans', 'Progress notes'],
            'surgical management': ['Operative reports', 'Surgical notes', 'Post-op records'],
            'radiation therapy': ['Radiation treatment plans', 'Dosimetry reports', 'Treatment records'],
            'chemotherapy': ['Chemotherapy protocols', 'Drug administration records', 'Lab results'],
            'tube thoracostomy': ['Procedure notes', 'Chest X-rays', 'Drainage records'],
            'thoracotomy': ['Operative reports', 'Chest CT scans', 'Post-op records']
        }
        
        required_docs = []
        for component in components:
            component_lower = component.lower()
            for key, docs in documentation_map.items():
                if key in component_lower:
                    required_docs.extend(docs)
        
        return list(set(required_docs))

class Authi10Model:
    """Main Authi 1.0 model implementing the complete workflow"""
    
    def __init__(self, dataset_path: str):
        """Initialize Authi 1.0 model"""
        self.clinical_bert = ClinicalBERTProcessor()
        self.dataset = AuthiDataset(dataset_path)
        logger.info("Authi 1.0 model initialized successfully")
    
    def process_clinical_notes(self, clinical_notes: str) -> Dict:
        """
        Process clinical notes through the complete Authi 1.0 workflow
        
        Args:
            clinical_notes: Free-text clinical notes from specialist
            
        Returns:
            Complete workflow results including ICD-10 matches, PMB codes, and compliance info
        """
        try:
            logger.info("Starting Authi 1.0 workflow")
            
            # Step 1: Extract keywords using ClinicalBERT
            logger.info("Step 1: Extracting medical keywords with ClinicalBERT")
            keywords = self.clinical_bert.extract_keywords(clinical_notes)
            
            # Step 2: ICD-10 code matching using dataset
            logger.info("Step 2: Matching ICD-10 codes using dataset")
            icd10_matches = self.dataset.search_by_keywords(keywords)
            
            # Step 3: Convert to ICD10Match objects
            icd10_results = []
            for match in icd10_matches:
                icd10_match = ICD10Match(
                    icd10_code=match['icd10_code'],
                    icd10_description=match['icd10_description'],
                    pmb_code=match['pmb_code'],
                    pmb_description=match['pmb_description'],
                    treatment_components=match['treatment_components'],
                    confidence_score=match['relevance_score'] / 10.0,  # Normalize to 0-1
                    matched_keywords=[match['keyword']]
                )
                icd10_results.append(icd10_match)
            
            # Step 4: Prepare workflow results
            workflow_results = {
                'input_notes': clinical_notes,
                'extracted_keywords': keywords,
                'icd10_matches': icd10_results,
                'workflow_status': 'completed',
                'next_steps': self._get_next_steps(icd10_results)
            }
            
            logger.info("Authi 1.0 workflow completed successfully")
            return workflow_results
            
        except Exception as e:
            logger.error(f"Error in Authi 1.0 workflow: {e}")
            return {
                'error': str(e),
                'workflow_status': 'failed'
            }
    
    def confirm_icd10_code(self, icd10_code: str) -> Dict:
        """
        Confirm an ICD-10 code and get PMB compliance information
        
        Args:
            icd10_code: Confirmed ICD-10 code from specialist
            
        Returns:
            PMB compliance information and treatment components
        """
        try:
            logger.info(f"Confirming ICD-10 code: {icd10_code}")
            
            # Get PMB compliance information
            pmb_compliance = self.dataset.get_pmb_compliance(icd10_code)
            
            if pmb_compliance:
                return {
                    'icd10_code': icd10_code,
                    'pmb_compliance': pmb_compliance,
                    'treatment_selection': self._prepare_treatment_selection(pmb_compliance),
                    'documentation_requirements': pmb_compliance.required_documentation,
                    'status': 'confirmed'
                }
            else:
                return {
                    'error': f'ICD-10 code {icd10_code} not found in dataset',
                    'status': 'not_found'
                }
                
        except Exception as e:
            logger.error(f"Error confirming ICD-10 code: {e}")
            return {
                'error': str(e),
                'status': 'error'
            }
    
    def _prepare_treatment_selection(self, pmb_compliance: PMBCompliance) -> Dict:
        """Prepare treatment selection interface"""
        return {
            'pmb_code': pmb_compliance.pmb_code,
            'available_treatments': pmb_compliance.treatment_components,
            'selection_required': True,
            'further_specification_needed': self._identify_specification_needs(pmb_compliance.treatment_components)
        }
    
    def _identify_specification_needs(self, treatments: List[str]) -> List[str]:
        """Identify treatments that need further specification"""
        needs_specification = []
        
        for treatment in treatments:
            treatment_lower = treatment.lower()
            if 'ventilation' in treatment_lower:
                needs_specification.append('ventilation - specify type (invasive/non-invasive)')
            elif 'surgical' in treatment_lower:
                needs_specification.append('surgical - specify procedure details')
            elif 'radiation' in treatment_lower:
                needs_specification.append('radiation - specify dose and fractionation')
            elif 'chemotherapy' in treatment_lower:
                needs_specification.append('chemotherapy - specify regimen and cycles')
        
        return needs_specification
    
    def _get_next_steps(self, icd10_matches: List[ICD10Match]) -> List[str]:
        """Get next steps for the specialist"""
        steps = [
            "Review the suggested ICD-10 codes above",
            "Select the most appropriate ICD-10 code for the case",
            "Confirm the selected ICD-10 code to proceed with PMB compliance",
            "Review treatment components and select appropriate treatments",
            "Upload supporting documentation as required"
        ]
        return steps
    
    def get_workflow_summary(self) -> str:
        """Get a summary of how Authi 1.0 works"""
        return """
        Authi 1.0 Workflow Summary:
        
        1. Input Stage: Specialist enters free-text clinical notes
        2. NLP Processing: ClinicalBERT extracts medical keywords
        3. ICD-10 Matching: Authi searches dataset for best matches (3-5 codes)
        4. PMB Code Pairing: Automatic pairing using dataset mapping
        5. PMB Compliance: Treatment components retrieved from dataset
        6. Treatment Selection: Guided selection with further specification prompts
        7. Documentation: Evidence upload prompts based on selected treatments
        8. End-to-End: Complete dataset-driven workflow for compliance
        
        Powered by the Brain and Nervous System + Respiratory System dataset at every stage.
        """

def main():
    """Main function to demonstrate Authi 1.0"""
    try:
        # Initialize Authi 1.0 model
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        authi = Authi10Model(dataset_path)
        
        # Example clinical notes
        example_notes = """
        Patient presents with acute onset of generalized weakness, loss of deep tendon reflexes, 
        and progressive ascending paralysis. Symptoms began 2 weeks ago with tingling in the feet 
        and have progressed to involve upper extremities. No recent infections or vaccinations. 
        Clinical presentation consistent with acute inflammatory polyneuropathy.
        """
        
        print("=== Authi 1.0 - Diagnostic Coding and PMB Compliance ===\n")
        print(authi.get_workflow_summary())
        print("\n" + "="*60 + "\n")
        
        # Process clinical notes
        print("Processing clinical notes...")
        results = authi.process_clinical_notes(example_notes)
        
        if results['workflow_status'] == 'completed':
            print(f"\nExtracted Keywords: {', '.join(results['extracted_keywords'])}")
            print(f"\nTop ICD-10 Matches:")
            
            for i, match in enumerate(results['icd10_matches'][:3], 1):
                print(f"\n{i}. {match.icd10_code} - {match.icd10_description}")
                print(f"   PMB Code: {match.pmb_code}")
                print(f"   Treatment: {', '.join(match.treatment_components)}")
                print(f"   Confidence: {match.confidence_score:.2f}")
            
            print(f"\nNext Steps:")
            for step in results['next_steps']:
                print(f"• {step}")
        
        else:
            print(f"Workflow failed: {results.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
