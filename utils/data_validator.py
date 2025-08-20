import validators
import re

class DataValidator:
    @staticmethod
    def validate_url(url):
        """Validate URL format"""
        return validators.url(url)
    
    @staticmethod
    def validate_course_query(query):
        """Validate course query"""
        if not query or len(query.strip()) < 2:
            return False, "Course query must be at least 2 characters long"
        
        if len(query) > 100:
            return False, "Course query must be less than 100 characters"
        
        return True, "Valid"
    
    @staticmethod
    def clean_course_query(query):
        """Clean and normalize course query"""
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', query.strip())
        return cleaned
