import os
import tempfile
from flask import Flask, request, jsonify
import fitz  # PyMuPDF
import docx2txt
import joblib
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max file size

# Model path from environment or default
BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.getenv('NAME_MODEL_PATH', os.path.join(BASE_DIR, '..', 'models', 'name_extraction_model.pkl'))

# Load the trained model
nlp = None
try:
    nlp = joblib.load(MODEL_PATH)
    print(f"Name extraction model loaded successfully from {MODEL_PATH}")
except Exception as e:
    print(f"Warning: Could not load model from {MODEL_PATH}: {e}")

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF using PyMuPDF"""
    text = ""
    try:
        with fitz.open(pdf_path) as doc:
            for page in doc:
                text += page.get_text()
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")

def extract_text_from_docx(docx_path):
    """Extract text from DOCX using docx2txt"""
    try:
        text = docx2txt.process(docx_path)
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from DOCX: {str(e)}")

def extract_name_from_text(text):
    """Extract name using the trained model"""
    if nlp is None:
        return None, "Model not available"
    
    try:
        doc = nlp(text)
        names = [ent.text for ent in doc.ents if ent.label_ == "NAME"]
        return names[0] if names else None, None
    except Exception as e:
        return None, f"Error extracting name: {str(e)}"

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    model_status = "loaded" if nlp is not None else "not_loaded"
    return jsonify({
        "status": "healthy",
        "model_status": model_status,
        "service": "name_extractor"
    })

@app.route('/extract', methods=['POST'])
def extract_name():
    """Extract name from uploaded file"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Check file extension
    filename = secure_filename(file.filename or '')
    file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    
    if file_ext not in ['pdf', 'docx']:
        return jsonify({'error': 'Unsupported file type. Only PDF and DOCX are supported.'}), 415
    
    # Save file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as temp_file:
        try:
            file.save(temp_file.name)
            
            # Extract text based on file type
            if file_ext == 'pdf':
                text = extract_text_from_pdf(temp_file.name)
            else:  # docx
                text = extract_text_from_docx(temp_file.name)
            
            # Extract name using ML model
            name, error = extract_name_from_text(text)
            
            response = {
                'name': name,
                'method': 'ml',
                'text_length': len(text) if text else 0
            }
            
            if error:
                response['error'] = error
            
            return jsonify(response)
            
        except Exception as e:
            return jsonify({
                'name': None,
                'method': 'ml',
                'error': str(e)
            }), 500
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file.name)
            except OSError:
                pass

if __name__ == '__main__':
    # Bind to localhost only for security
    app.run(host='127.0.0.1', port=7001, debug=False, threaded=True)