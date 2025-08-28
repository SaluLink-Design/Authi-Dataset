"""
Authi 1.0 Web API
Flask-based REST API for the Authi 1.0 AI model
Provides endpoints for diagnostic coding and PMB compliance workflow
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import logging
from authi_model import Authi10Model
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Global Authi model instance
authi_model = None

def initialize_authi():
    """Initialize the Authi 1.0 model"""
    global authi_model
    try:
        dataset_path = "Brain and nervous system and respiratory system. csv.csv"
        authi_model = Authi10Model(dataset_path)
        logger.info("Authi 1.0 model initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Authi model: {e}")
        return False

@app.route('/', methods=['GET'])
def index():
    """Serve the main web interface"""
    return render_template('index.html')

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Authi 1.0 API',
        'version': '1.0.0'
    })

@app.route('/api/workflow-summary', methods=['GET'])
def get_workflow_summary():
    """Get Authi 1.0 workflow summary"""
    if not authi_model:
        return jsonify({'error': 'Authi model not initialized'}), 500
    
    try:
        summary = authi_model.get_workflow_summary()
        return jsonify({
            'summary': summary,
            'status': 'success'
        })
    except Exception as e:
        logger.error(f"Error getting workflow summary: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/process-notes', methods=['POST'])
def process_clinical_notes():
    """
    Process clinical notes through Authi 1.0 workflow
    
    Expected JSON payload:
    {
        "clinical_notes": "Patient presents with acute onset of generalized weakness..."
    }
    """
    if not authi_model:
        return jsonify({'error': 'Authi model not initialized'}), 500
    
    try:
        data = request.get_json()
        
        if not data or 'clinical_notes' not in data:
            return jsonify({'error': 'Missing clinical_notes in request body'}), 400
        
        clinical_notes = data['clinical_notes']
        
        if not clinical_notes or not clinical_notes.strip():
            return jsonify({'error': 'Clinical notes cannot be empty'}), 400
        
        logger.info(f"Processing clinical notes: {len(clinical_notes)} characters")
        
        # Process through Authi 1.0 workflow
        results = authi_model.process_clinical_notes(clinical_notes)
        
        if results['workflow_status'] == 'completed':
            # Convert dataclass objects to dictionaries for JSON serialization
            serialized_results = {
                'input_notes': results['input_notes'],
                'extracted_keywords': results['extracted_keywords'],
                'icd10_matches': [
                    {
                        'icd10_code': match.icd10_code,
                        'icd10_description': match.icd10_description,
                        'pmb_code': match.pmb_code,
                        'pmb_description': match.pmb_description,
                        'treatment_components': match.treatment_components,
                        'confidence_score': match.confidence_score,
                        'matched_keywords': match.matched_keywords
                    }
                    for match in results['icd10_matches']
                ],
                'workflow_status': results['workflow_status'],
                'next_steps': results['next_steps']
            }
            
            return jsonify({
                'status': 'success',
                'results': serialized_results
            })
        else:
            return jsonify({
                'status': 'failed',
                'error': results.get('error', 'Unknown error')
            }), 500
            
    except Exception as e:
        logger.error(f"Error processing clinical notes: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/confirm-icd10', methods=['POST'])
def confirm_icd10_code():
    """
    Confirm an ICD-10 code and get PMB compliance information
    
    Expected JSON payload:
    {
        "icd10_code": "G61.0"
    }
    """
    if not authi_model:
        return jsonify({'error': 'Authi model not initialized'}), 500
    
    try:
        data = request.get_json()
        
        if not data or 'icd10_code' not in data:
            return jsonify({'error': 'Missing icd10_code in request body'}), 400
        
        icd10_code = data['icd10_code']
        
        if not icd10_code or not icd10_code.strip():
            return jsonify({'error': 'ICD-10 code cannot be empty'}), 400
        
        logger.info(f"Confirming ICD-10 code: {icd10_code}")
        
        # Confirm ICD-10 code and get PMB compliance
        results = authi_model.confirm_icd10_code(icd10_code)
        
        if results['status'] == 'confirmed':
            # Convert dataclass objects to dictionaries for JSON serialization
            serialized_results = {
                'icd10_code': results['icd10_code'],
                'pmb_compliance': {
                    'pmb_code': results['pmb_compliance'].pmb_code,
                    'pmb_description': results['pmb_compliance'].pmb_description,
                    'icd10_code': results['pmb_compliance'].icd10_code,
                    'treatment_components': results['pmb_compliance'].treatment_components,
                    'required_documentation': results['pmb_compliance'].required_documentation,
                    'compliance_status': results['pmb_compliance'].compliance_status
                },
                'treatment_selection': results['treatment_selection'],
                'documentation_requirements': results['documentation_requirements'],
                'status': results['status']
            }
            
            return jsonify({
                'status': 'success',
                'results': serialized_results
            })
        else:
            return jsonify({
                'status': 'failed',
                'error': results.get('error', 'Unknown error')
            }), 400
            
    except Exception as e:
        logger.error(f"Error confirming ICD-10 code: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/dataset-info', methods=['GET'])
def get_dataset_info():
    """Get information about the loaded dataset"""
    if not authi_model:
        return jsonify({'error': 'Authi model not initialized'}), 500
    
    try:
        dataset = authi_model.dataset
        return jsonify({
            'status': 'success',
            'dataset_info': {
                'total_records': len(dataset.data),
                'icd10_codes_count': len(dataset.icd10_index),
                'pmb_codes_count': len(dataset.pmb_index),
                'dataset_path': dataset.dataset_path
            }
        })
    except Exception as e:
        logger.error(f"Error getting dataset info: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search-dataset', methods=['POST'])
def search_dataset():
    """
    Search the dataset by keywords
    
    Expected JSON payload:
    {
        "keywords": ["weakness", "paralysis", "acute"]
    }
    """
    if not authi_model:
        return jsonify({'error': 'Authi model not initialized'}), 500
    
    try:
        data = request.get_json()
        
        if not data or 'keywords' not in data:
            return jsonify({'error': 'Missing keywords in request body'}), 400
        
        keywords = data['keywords']
        
        if not keywords or not isinstance(keywords, list):
            return jsonify({'error': 'Keywords must be a non-empty list'}), 400
        
        logger.info(f"Searching dataset with keywords: {keywords}")
        
        # Search dataset
        matches = authi_model.dataset.search_by_keywords(keywords)
        
        return jsonify({
            'status': 'success',
            'keywords': keywords,
            'matches': matches,
            'total_matches': len(matches)
        })
        
    except Exception as e:
        logger.error(f"Error searching dataset: {e}")
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Initialize Authi model
    if initialize_authi():
        logger.info("Starting Authi 1.0 API server...")
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True
        )
    else:
        logger.error("Failed to initialize Authi model. Exiting.")
        exit(1)
