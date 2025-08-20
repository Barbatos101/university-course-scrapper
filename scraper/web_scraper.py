import requests
from bs4 import BeautifulSoup
import time
import re
from urllib.parse import urljoin, urlparse
from config import Config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UniversityScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': Config.USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def is_valid_url(self, url):
        """Validate URL format"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def get_page_content(self, url):
        """Fetch and parse webpage content"""
        try:
            if not self.is_valid_url(url):
                return None
            
            response = self.session.get(url, timeout=Config.REQUEST_TIMEOUT)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'lxml')
            return soup
            
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            return None
    
    def find_course_related_links(self, base_url, course_query):
        """Find links related to courses, academics, admissions"""
        soup = self.get_page_content(base_url)
        if not soup:
            return []
        
        course_keywords = [
            'course', 'program', 'academic', 'degree', 'major',
            'curriculum', 'study', 'education', 'department'
        ]
        
        admission_keywords = [
            'admission', 'apply', 'application', 'enroll',
            'requirement', 'eligibility', 'fee', 'tuition', 'cost'
        ]
        
        all_keywords = course_keywords + admission_keywords
        relevant_links = set()
        
        # Find all links
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            text = link.get_text().lower()
            
            # Convert relative URLs to absolute
            full_url = urljoin(base_url, href)
            
            # Check if link is relevant
            if any(keyword in text for keyword in all_keywords) or \
               any(keyword in href.lower() for keyword in all_keywords):
                relevant_links.add(full_url)
        
        return list(relevant_links)[:10]  # Limit to top 10 relevant links
    
    def extract_text_content(self, soup):
        """Extract clean text content from soup"""
        if not soup:
            return ""
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text content
        text = soup.get_text()
        
        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def scrape_university_data(self, university_url, course_query):
        """Main scraping function"""
        logger.info(f"Starting scrape for {university_url}, course: {course_query}")
        
        # Get main page content
        main_soup = self.get_page_content(university_url)
        if not main_soup:
            return {"error": "Unable to access the university website"}
        
        # Extract main page content
        main_content = self.extract_text_content(main_soup)
        
        # Find relevant course/admission links
        relevant_links = self.find_course_related_links(university_url, course_query)
        
        # Scrape content from relevant pages
        additional_content = []
        for link in relevant_links[:5]:  # Limit to 5 pages to avoid overloading
            time.sleep(Config.DELAY_BETWEEN_REQUESTS)  # Be respectful
            
            page_soup = self.get_page_content(link)
            if page_soup:
                page_content = self.extract_text_content(page_soup)
                if len(page_content) > 100:  # Only include substantial content
                    additional_content.append({
                        'url': link,
                        'content': page_content[:2000]  # Limit content length
                    })
        
        return {
            'main_content': main_content[:3000],  # Limit main content
            'additional_pages': additional_content,
            'total_pages_scraped': len(additional_content) + 1
        }
