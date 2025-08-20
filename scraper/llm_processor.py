import json
import re
import requests
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class LLMProcessor:
    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "phi3:mini"):
        self.ollama_url = ollama_url.rstrip('/')
        self.model = model
        self.session = requests.Session()
        self._test_connection()
    
    def _test_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            response = self.session.get(f"{self.ollama_url}/api/tags")
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [model['name'] for model in models]
                logger.info(f"Available models: {model_names}")
                
                if self.model not in model_names:
                    phi_variations = ['phi3:mini', 'phi3', 'phi:latest', 'phi']
                    for variation in phi_variations:
                        if variation in model_names:
                            self.model = variation
                            logger.info(f"Switched to available Phi model: {self.model}")
                            break
                    else:
                        if model_names:
                            self.model = model_names[0]
                            logger.warning(f"No Phi model found, using: {self.model}")
                        else:
                            logger.error("No models available in Ollama")
                            return False
                
                logger.info(f"Successfully connected to Ollama server using model: {self.model}")
                return True
            else:
                logger.error("Failed to connect to Ollama server")
                return False
        except Exception as e:
            logger.error(f"Error connecting to Ollama: {e}")
            return False
    
    def _call_ollama(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """Make API call to Ollama server"""
        for attempt in range(max_retries):
            try:
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.0,
                        "top_p": 0.1,
                        "top_k": 10,
                        "repeat_penalty": 1.1,
                        "num_predict": 800,
                        "stop": ["\n\n\n", "Human:", "Assistant:"]
                    }
                }
                
                response = self.session.post(
                    f"{self.ollama_url}/api/generate",
                    json=payload,
                    timeout=45
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('response', '').strip()
                else:
                    logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout on attempt {attempt + 1}, retrying...")
            except Exception as e:
                logger.error(f"Error calling Ollama (attempt {attempt + 1}): {e}")
            
            if attempt < max_retries - 1:
                import time
                time.sleep(1)
        
        return None
    
    def create_extraction_prompt(self, content: str, course_query: str) -> str:
        """Create prompt for course information extraction"""
        if len(content) > 6000:
            content = content[:6000] + "...[truncated]"
        
        prompt = f"""Extract course information from university website content.

Course Query: {course_query}

Website Content:
{content}

Task: Extract information about "{course_query}" and return a JSON object with this exact structure:

{{
    "course_name": "course name or 'Not found'",
    "fee_details": "fees and costs or 'Not found'",
    "eligibility_criteria": "admission requirements or 'Not found'",
    "application_deadlines": "deadlines or 'Not found'",
    "scholarship_details": "scholarships or 'Not found'",
    "course_duration": "duration or 'Not found'",
    "prerequisites": "prerequisites or 'Not found'",
    "contact_information": "contact details or 'Not found'",
    "course_description": "description or 'Not found'"
}}

Return only the JSON object:"""
        return prompt
    
    def clean_json_response(self, response: str) -> Dict[str, Any]:
        """Clean and parse JSON response"""
        if not response:
            return self.create_default_response("Empty response from LLM")
        
        try:
            cleaned = response.strip()
            
            # Remove markdown code blocks
            
            cleaned = re.sub(r'```', '', cleaned)
            
            # Find JSON object
            json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                parsed_json = json.loads(json_str)
                
                # Ensure all required fields exist
                required_fields = [
                    'course_name', 'fee_details', 'eligibility_criteria',
                    'application_deadlines', 'scholarship_details', 'course_duration',
                    'prerequisites', 'contact_information', 'course_description'
                ]
                
                for field in required_fields:
                    if field not in parsed_json or not parsed_json[field]:
                        parsed_json[field] = "Not found"
                
                return parsed_json
            else:
                raise ValueError("No JSON object found in response")
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            return self.create_default_response(f"JSON parsing failed: {str(e)}")
        except Exception as e:
            logger.error(f"Error processing response: {e}")
            return self.create_default_response(f"Processing error: {str(e)}")
    
    def create_default_response(self, error_message: str = "Unknown error") -> Dict[str, Any]:
        """Create default response structure"""
        return {
            "course_name": "Not found",
            "fee_details": "Not found", 
            "eligibility_criteria": "Not found",
            "application_deadlines": "Not found",
            "scholarship_details": "Not found",
            "course_duration": "Not found",
            "prerequisites": "Not found",
            "contact_information": "Not found",
            "course_description": "Not found",
            "extraction_status": f"Failed - {error_message}",
            "pages_processed": 0
        }
    
    def process_scraped_data(self, scraped_data: Dict[str, Any], course_query: str) -> Dict[str, Any]:
        """Process scraped data using LLM"""
        try:
            all_content = scraped_data.get('main_content', '')
            
            additional_pages = scraped_data.get('additional_pages', [])
            for page_data in additional_pages:
                page_content = page_data.get('content', '')
                if page_content:
                    all_content += f"\n\n{page_content}"
            
            if not all_content.strip():
                return self.create_default_response("No content to process")
            
            if len(all_content) > 7000:
                all_content = all_content[:7000] + "\n[Content truncated]"
            
            prompt = self.create_extraction_prompt(all_content, course_query)
            
            logger.info(f"Processing with model for course: {course_query}")
            response = self._call_ollama(prompt)
            
            if not response:
                return self.create_default_response("No response from model")
            
            extracted_data = self.clean_json_response(response)
            
            extracted_data['extraction_status'] = 'Success'
            extracted_data['pages_processed'] = scraped_data.get('total_pages_scraped', 1)
            extracted_data['model_used'] = self.model
            
            logger.info("Successfully extracted course information")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error processing with LLM: {e}")
            return self.create_default_response(f"Processing error: {str(e)}")


def test_processor():
    """Test function"""
    processor = LLMProcessor()
    
    test_data = {
        'main_content': "Computer Science Master's Program. Tuition: $15,000. Duration: 2 years.",
        'additional_pages': [],
        'total_pages_scraped': 1
    }
    
    result = processor.process_scraped_data(test_data, "Computer Science")
    print("Test Result:")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    test_processor()
