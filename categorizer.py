"""
Document Categorizer Module
Classifies EPC documents into infrastructure categories
Designed to be easily upgradeable to LLM-based classification
"""

import re
from pathlib import Path
from typing import Dict, Optional, Tuple
import PyPDF2
import logging

from config import CATEGORIES, DATA_DIR

logger = logging.getLogger(__name__)


class DocumentCategorizer:
    """
    Categorizes EPC documents based on content analysis
    
    Current implementation: Keyword-based classification
    Future upgrade path: Replace analyze_content() with LLM API call
    """
    
    def __init__(self):
        self.categories = CATEGORIES
        self.category_scores = {}
        
    def extract_text_from_pdf(self, pdf_path: Path, max_pages: int = 5) -> str:
        """
        Extract text from first few pages of PDF
        
        Args:
            pdf_path: Path to PDF file
            max_pages: Maximum pages to extract (for efficiency)
            
        Returns:
            Extracted text content
        """
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                
                # Extract text from first few pages
                pages_to_read = min(len(reader.pages), max_pages)
                for page_num in range(pages_to_read):
                    page = reader.pages[page_num]
                    text += page.extract_text() + "\n"
                
                return text.lower()
        except Exception as e:
            logger.error(f"Error extracting text from {pdf_path.name}: {str(e)}")
            return ""
    
    def analyze_filename(self, filename: str) -> Dict[str, int]:
        """
        Analyze filename for category keywords
        
        Args:
            filename: Name of the file
            
        Returns:
            Dictionary of category scores
        """
        scores = {category: 0 for category in self.categories.keys()}
        filename_lower = filename.lower()
        
        for category, keywords in self.categories.items():
            for keyword in keywords:
                if keyword in filename_lower:
                    # Filename matches are weighted higher
                    scores[category] += 3
        
        return scores
    
    def analyze_content(self, text: str) -> Dict[str, int]:
        """
        Analyze document content for category keywords
        
        UPGRADE PATH FOR LLM:
        Replace this method with:
        def analyze_content(self, text: str) -> Dict[str, int]:
            # Truncate text to token limit
            truncated_text = text[:4000]
            
            # Call LLM API
            prompt = f'''Classify this EPC document into one of these categories:
            {list(self.categories.keys())}
            
            Document excerpt:
            {truncated_text}
            
            Return only the category name.'''
            
            category = llm_api_call(prompt)
            return {category: 100}
        
        Args:
            text: Document text content
            
        Returns:
            Dictionary of category scores
        """
        scores = {category: 0 for category in self.categories.keys()}
        
        if not text:
            return scores
        
        # Count keyword occurrences
        for category, keywords in self.categories.items():
            for keyword in keywords:
                # Use word boundaries to avoid partial matches
                pattern = r'\b' + re.escape(keyword) + r'\b'
                matches = len(re.findall(pattern, text))
                scores[category] += matches
        
        return scores
    
    def classify_document(self, pdf_path: Path) -> Tuple[str, float]:
        """
        Classify a document into a category
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (category_name, confidence_score)
        """
        # Analyze filename
        filename_scores = self.analyze_filename(pdf_path.name)
        
        # Extract and analyze content
        text = self.extract_text_from_pdf(pdf_path)
        content_scores = self.analyze_content(text)
        
        # Combine scores (filename weighted 2x)
        combined_scores = {}
        for category in self.categories.keys():
            combined_scores[category] = (
                filename_scores[category] * 2 + 
                content_scores[category]
            )
        
        # Find category with highest score
        max_score = max(combined_scores.values())
        
        if max_score == 0:
            # No keywords found
            return "unknown", 0.0
        
        # Get category with highest score
        best_category = max(combined_scores, key=combined_scores.get)
        
        # Calculate confidence (normalized score)
        total_score = sum(combined_scores.values())
        confidence = combined_scores[best_category] / total_score if total_score > 0 else 0.0
        
        logger.info(f"Classified '{pdf_path.name}' as '{best_category}' (confidence: {confidence:.2f})")
        logger.debug(f"Scores: {combined_scores}")
        
        return best_category, confidence
    
    def categorize_and_move(self, pdf_path: Path) -> Path:
        """
        Categorize document and move to appropriate folder
        
        Args:
            pdf_path: Path to PDF file to categorize
            
        Returns:
            New path after moving to category folder
        """
        category, confidence = self.classify_document(pdf_path)
        
        # Determine destination folder
        dest_folder = DATA_DIR / category
        dest_folder.mkdir(parents=True, exist_ok=True)
        
        # Move file
        dest_path = dest_folder / pdf_path.name
        
        # Handle duplicate filenames
        counter = 1
        while dest_path.exists():
            name_parts = pdf_path.stem, counter, pdf_path.suffix
            dest_path = dest_folder / f"{name_parts[0]}_{name_parts[1]}{name_parts[2]}"
            counter += 1
        
        pdf_path.rename(dest_path)
        logger.info(f"Moved to {category}/ folder: {dest_path.name}")
        
        return dest_path


class LLMCategorizer(DocumentCategorizer):
    """
    LLM-based categorizer (placeholder for future implementation)
    
    To implement:
    1. Add your LLM API credentials to config
    2. Implement the LLM API call in analyze_content()
    3. Use this class instead of DocumentCategorizer
    
    Example:
        categorizer = LLMCategorizer(api_key="your-key")
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        super().__init__()
        self.api_key = api_key
        self.model = model
        
    def analyze_content(self, text: str) -> Dict[str, int]:
        """
        LLM-based content analysis (to be implemented)
        
        Example implementation:
        
        import openai
        
        def analyze_content(self, text: str) -> Dict[str, int]:
            truncated_text = text[:4000]
            
            prompt = f'''Classify this Indian infrastructure EPC document.
            
            Categories: {list(self.categories.keys())}
            
            Document excerpt:
            {truncated_text}
            
            Return ONLY the category name that best fits.'''
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            category = response.choices[0].message.content.strip().lower()
            
            if category in self.categories:
                return {category: 100}
            return {category: 0 for category in self.categories}
        """
        # For now, fall back to keyword-based
        logger.warning("LLM categorizer not implemented, using keyword-based fallback")
        return super().analyze_content(text)


if __name__ == "__main__":
    # Test categorizer
    import sys
    logging.basicConfig(level=logging.INFO)
    
    if len(sys.argv) > 1:
        test_file = Path(sys.argv[1])
        if test_file.exists():
            categorizer = DocumentCategorizer()
            category, confidence = categorizer.classify_document(test_file)
            print(f"\nFile: {test_file.name}")
            print(f"Category: {category}")
            print(f"Confidence: {confidence:.2%}")
        else:
            print(f"File not found: {test_file}")
    else:
        print("Usage: python categorizer.py <pdf_file>")