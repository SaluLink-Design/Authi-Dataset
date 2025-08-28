# Authi 1.0 - Diagnostic Coding & PMB Compliance AI Model

## Overview

Authi 1.0 is SaluLink's first operational model for automating diagnostic coding and Prescribed Minimum Benefit (PMB) compliance. It uses ClinicalBERT for natural language processing and the Brain and Nervous System + Respiratory System dataset as the structured source of ICD-10 codes, PMB codes, and treatment components.

## 🚀 Key Features

- **ClinicalBERT Integration**: Advanced NLP processing for medical terminology extraction
- **Dataset-Driven Matching**: Comprehensive ICD-10 code matching using structured medical data
- **PMB Compliance Automation**: Automatic PMB code pairing and treatment component identification
- **Treatment Guidance**: Structured treatment selection with further specification prompts
- **Documentation Requirements**: Evidence-based compliance with required documentation mapping
- **Web Interface**: Beautiful, responsive web UI for easy interaction
- **REST API**: Full API access for integration with existing systems

## 🔄 Complete Workflow

### 1. Input Stage – Specialist Notes

- Specialist enters free-text clinical notes (typed or uploaded)
- Notes may include symptoms, signs, diagnoses, and medical terminology

### 2. NLP Processing – ClinicalBERT

- ClinicalBERT analyses the note and extracts keywords
- Example extraction: "weakness, loss of reflexes, acute onset"
- Keywords are passed to Authi 1.0 for dataset-driven matching

### 3. ICD-10 Code Matching – Authi 1.0 with Dataset

- Authi 1.0 searches the Brain and Nervous System + Respiratory System dataset
- Returns 3–5 of the most accurate ICD-10 codes
- Specialist reviews and confirms one ICD-10 code

### 4. PMB Code Pairing – Dataset Mapping

- Automatic pairing of ICD-10 code with corresponding PMB code
- Example: ICD-10 G61 → PMB 906A

### 5. PMB Compliance – Treatment Components

- Retrieves defined treatment components for compliance
- Example: PMB 906A includes Medical management, Ventilation, Plasmapheresis

### 6. Treatment Selection and Detailing

- Guided selection of treatment components from dataset
- Further specification prompts for complex treatments
- Ensures structured treatment recording

### 7. Documentation & Evidence

- Prompts for supporting file uploads based on selected treatments
- Ensures compliance is evidence-backed and auditable

## 🛠️ Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone or download the project files
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

### Dataset

Ensure the dataset file `Brain and nervous system and respiratory system. csv.csv` is in the project root directory.

## 🚀 Usage

### Command Line Interface

Run the model directly from command line:

```bash
python authi_model.py
```

### Web Interface

1. Start the Flask API server:

```bash
python authi_api.py
```

2. Open your browser and navigate to:

```
http://localhost:5000
```

3. Use the web interface to:
   - Enter clinical notes
   - Process with Authi 1.0
   - Review ICD-10 matches
   - Confirm codes and get PMB compliance
   - View treatment components and documentation requirements

### API Endpoints

#### Health Check

```bash
GET /health
```

#### Process Clinical Notes

```bash
POST /api/process-notes
Content-Type: application/json

{
    "clinical_notes": "Patient presents with acute onset of generalized weakness..."
}
```

#### Confirm ICD-10 Code

```bash
POST /api/confirm-icd10
Content-Type: application/json

{
    "icd10_code": "G61.0"
}
```

#### Get Dataset Info

```bash
GET /api/dataset-info
```

#### Search Dataset

```bash
POST /api/search-dataset
Content-Type: application/json

{
    "keywords": ["weakness", "paralysis", "acute"]
}
```

## 📊 Dataset Structure

The Brain and Nervous System + Respiratory System dataset contains:

- **PMB Code**: Prescribed Minimum Benefit code
- **PMB Description**: Description of the PMB condition
- **Treatment Component**: Required treatment components
- **ICD10 Code**: International Classification of Diseases code
- **ICD10 Description**: Description of the ICD-10 condition
- **Comments**: Additional notes and conditions

## 🔧 Technical Architecture

### Core Components

1. **ClinicalBERTProcessor**: NLP processing using ClinicalBERT or fallback models
2. **AuthiDataset**: Dataset management and indexing for fast lookups
3. **Authi10Model**: Main workflow orchestration
4. **Flask API**: RESTful web service
5. **Web Interface**: HTML/CSS/JavaScript frontend

### Data Flow

```
Clinical Notes → ClinicalBERT → Keywords → Dataset Search → ICD-10 Matches → PMB Compliance → Treatment Components → Documentation Requirements
```

### Fallback Mechanisms

- ClinicalBERT → Sentence Transformers → Pattern Matching
- Ensures robust operation even with model loading issues

## 📈 Performance Features

- **Fast Indexing**: Pre-built indexes for ICD-10 and PMB codes
- **Intelligent Ranking**: Relevance scoring based on keyword matches
- **Deduplication**: Automatic removal of duplicate matches
- **Confidence Scoring**: Normalized confidence scores (0-1) for all matches

## 🎯 Use Cases

- **Medical Specialists**: Streamlined diagnostic coding workflow
- **Healthcare Administrators**: Automated PMB compliance checking
- **Medical Coders**: AI-assisted ICD-10 code selection
- **Compliance Officers**: Evidence-based treatment verification
- **Healthcare Systems**: Integration with existing EMR/EHR systems

## 🔒 Security & Compliance

- **Data Privacy**: No patient data is stored or transmitted
- **Local Processing**: All processing occurs on local infrastructure
- **Audit Trail**: Complete workflow logging for compliance
- **Error Handling**: Graceful fallbacks and comprehensive error reporting

## 🚧 Troubleshooting

### Common Issues

1. **Model Loading Errors**: Check internet connection for ClinicalBERT download
2. **Dataset Errors**: Verify CSV file path and format
3. **API Connection**: Ensure Flask server is running on correct port
4. **Memory Issues**: Large datasets may require additional RAM

### Logging

All operations are logged with detailed information. Check console output for debugging.

## 🔮 Future Enhancements

- **Additional Medical Specialties**: Expand beyond brain/nervous/respiratory systems
- **Machine Learning**: Enhanced matching algorithms with training data
- **Integration APIs**: Direct EMR/EHR system integration
- **Mobile App**: Native mobile application for specialists
- **Multi-language Support**: International medical terminology support

## 📞 Support

For technical support or feature requests, please contact the SaluLink development team.

## 📄 License

This project is proprietary software developed by SaluLink. All rights reserved.

---

**Authi 1.0** - Revolutionizing diagnostic coding and PMB compliance through AI-powered automation.
