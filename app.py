from flask import Flask, render_template, request, jsonify, flash
from scraper.web_scraper import UniversityScraper
from scraper.llm_processor import LLMProcessor
from utils.data_validator import DataValidator
from config import Config
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

# Initialize components
scraper = UniversityScraper()
llm_processor = LLMProcessor()
validator = DataValidator()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape_course():
    try:
        # Get form data
        university_url = request.form.get('university_url', '').strip()
        course_query = request.form.get('course_query', '').strip()
        
        # Validate inputs
        if not validator.validate_url(university_url):
            flash('Please enter a valid university website URL', 'error')
            return render_template('index.html')
        
        is_valid_query, query_message = validator.validate_course_query(course_query)
        if not is_valid_query:
            flash(query_message, 'error')
            return render_template('index.html')
        
        # Clean course query
        course_query = validator.clean_course_query(course_query)
        
        # Add protocol if missing
        if not university_url.startswith(('http://', 'https://')):
            university_url = 'https://' + university_url
        
        # Scrape data
        logger.info(f"Starting scrape for {university_url}")
        scraped_data = scraper.scrape_university_data(university_url, course_query)
        
        if 'error' in scraped_data:
            flash(scraped_data['error'], 'error')
            return render_template('index.html')
        
        # Process with LLM
        logger.info("Processing scraped data with LLM")
        course_data = llm_processor.process_scraped_data(scraped_data, course_query)
        
        return render_template('results.html', 
                             course_data=course_data, 
                             university_url=university_url,
                             course_query=course_query)
    
    except Exception as e:
        logger.error(f"Error in scrape_course: {e}")
        flash('An error occurred while processing your request. Please try again.', 'error')
        return render_template('index.html')

@app.route('/api/scrape', methods=['POST'])
def api_scrape():
    """API endpoint for programmatic access"""
    try:
        data = request.get_json()
        university_url = data.get('university_url', '').strip()
        course_query = data.get('course_query', '').strip()
        
        # Validate inputs
        if not validator.validate_url(university_url):
            return jsonify({'error': 'Invalid university URL'}), 400
        
        is_valid_query, query_message = validator.validate_course_query(course_query)
        if not is_valid_query:
            return jsonify({'error': query_message}), 400
        
        # Process request
        course_query = validator.clean_course_query(course_query)
        
        if not university_url.startswith(('http://', 'https://')):
            university_url = 'https://' + university_url
        
        scraped_data = scraper.scrape_university_data(university_url, course_query)
        
        if 'error' in scraped_data:
            return jsonify({'error': scraped_data['error']}), 400
        
        course_data = llm_processor.process_scraped_data(scraped_data, course_query)
        
        return jsonify({
            'success': True,
            'data': course_data,
            'university_url': university_url,
            'course_query': course_query
        })
    
    except Exception as e:
        logger.error(f"Error in API endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
