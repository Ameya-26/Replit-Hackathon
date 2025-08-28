import os
import logging
from flask import Flask, render_template, request, flash, redirect, url_for
from werkzeug.utils import secure_filename
from services import extract_medicines_from_image, search_medicine_alternatives
import base64

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

# Configure upload settings
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search_text', methods=['POST'])
def search_text():
    try:
        medicine_name = request.form.get('medicine_name', '').strip()
        
        if not medicine_name:
            flash('Please enter a medicine name.', 'error')
            return redirect(url_for('index'))
        
        if len(medicine_name) < 2:
            flash('Medicine name must be at least 2 characters long.', 'error')
            return redirect(url_for('index'))
        
        # Search for alternatives
        alternatives = search_medicine_alternatives(medicine_name)
        
        if not alternatives:
            flash(f'No alternatives found for "{medicine_name}". Please try a different medicine name.', 'warning')
            return redirect(url_for('index'))
        
        return render_template('results.html', 
                             medicine=medicine_name, 
                             alternatives=alternatives,
                             search_type='text')
        
    except Exception as e:
        logging.error(f"Error in text search: {str(e)}")
        flash('An error occurred while searching for alternatives. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/search_image', methods=['POST'])
def search_image():
    try:
        if 'prescription_image' not in request.files:
            flash('No file selected. Please choose an image file.', 'error')
            return redirect(url_for('index'))
        
        file = request.files['prescription_image']
        
        if file.filename == '':
            flash('No file selected. Please choose an image file.', 'error')
            return redirect(url_for('index'))
        
        if not allowed_file(file.filename):
            flash('Invalid file type. Please upload a PNG, JPG, JPEG, GIF, BMP, or WEBP image.', 'error')
            return redirect(url_for('index'))
        
        # Read and encode the image
        image_data = file.read()
        if len(image_data) == 0:
            flash('The uploaded file is empty. Please try a different image.', 'error')
            return redirect(url_for('index'))
        
        # Convert to base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Extract medicines from image
        medicines = extract_medicines_from_image(base64_image)
        
        if not medicines:
            flash('No medicines found in the prescription image. Please ensure the image is clear and contains readable medicine names.', 'warning')
            return redirect(url_for('index'))
        
        # Search for alternatives for the first medicine found
        primary_medicine = medicines[0]
        alternatives = search_medicine_alternatives(primary_medicine)
        
        if not alternatives:
            flash(f'No alternatives found for "{primary_medicine}". Please try uploading a different prescription.', 'warning')
            return redirect(url_for('index'))
        
        return render_template('results.html', 
                             medicine=primary_medicine, 
                             alternatives=alternatives,
                             all_medicines=medicines,
                             search_type='image')
        
    except Exception as e:
        logging.error(f"Error in image search: {str(e)}")
        flash('An error occurred while processing the prescription image. Please try again with a clearer image.', 'error')
        return redirect(url_for('index'))

@app.errorhandler(413)
def too_large(e):
    flash('File too large. Please upload an image smaller than 16MB.', 'error')
    return redirect(url_for('index'))

@app.errorhandler(404)
def not_found(e):
    return render_template('index.html'), 404

@app.errorhandler(500)
def server_error(e):
    logging.error(f"Server error: {str(e)}")
    flash('An internal server error occurred. Please try again later.', 'error')
    return redirect(url_for('index'))
