"""
Example: Using the EPC Agent Programmatically

This script demonstrates how to use the agent components
independently and customize behavior for specific use cases.
"""

import asyncio
import logging
from pathlib import Path

from agent import EPCAgent
from downloader import DocumentDownloader
from categorizer import DocumentCategorizer
from config import setup_directories

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def example_1_basic_agent():
    """Example 1: Run agent with default settings"""
    logger.info("Example 1: Basic Agent")
    
    setup_directories()
    agent = EPCAgent(headless=True)
    
    # Run with just a few queries
    custom_queries = [
        "india road construction tender pdf",
        "nhai highway project document"
    ]
    
    await agent.run(queries=custom_queries, continuous=False)
    agent.print_stats()


async def example_2_custom_search():
    """Example 2: Custom search and download logic"""
    logger.info("Example 2: Custom Search")
    
    setup_directories()
    agent = EPCAgent(headless=True)
    
    # Search for a specific topic
    query = "solar power plant tender india pdf"
    results = agent.search_web(query, max_results=10)
    
    logger.info(f"Found {len(results)} results for '{query}'")
    
    # Process only high-priority results
    for result in results[:5]:
        logger.info(f"Processing: {result.get('title', 'N/A')}")
        # Custom processing here


def example_3_direct_download():
    """Example 3: Download specific URLs"""
    logger.info("Example 3: Direct Download")
    
    setup_directories()
    
    downloader = DocumentDownloader()
    categorizer = DocumentCategorizer()
    
    # List of known PDF URLs
    pdf_urls = [
        "https://example.com/tender1.pdf",
        "https://example.com/tender2.pdf",
    ]
    
    for url in pdf_urls:
        logger.info(f"Downloading: {url}")
        
        # Download
        temp_path = downloader.download_pdf(url)
        
        if temp_path:
            # Categorize
            final_path = categorizer.categorize_and_move(temp_path)
            
            # Mark as downloaded
            category = final_path.parent.name
            downloader.mark_as_downloaded(url, final_path, category)
            
            logger.info(f"✓ Saved to: {final_path}")
    
    # Print stats
    stats = downloader.get_stats()
    logger.info(f"Total downloaded: {stats['total_files']} files ({stats['total_size_gb']:.2f} GB)")


def example_4_custom_categorization():
    """Example 4: Custom categorization logic"""
    logger.info("Example 4: Custom Categorization")
    
    from config import DATA_DIR
    
    categorizer = DocumentCategorizer()
    
    # Find uncategorized PDFs
    unknown_dir = DATA_DIR / "unknown"
    
    if unknown_dir.exists():
        for pdf_file in unknown_dir.glob("*.pdf"):
            logger.info(f"Re-categorizing: {pdf_file.name}")
            
            # Get classification
            category, confidence = categorizer.classify_document(pdf_file)
            
            logger.info(f"  Category: {category} (confidence: {confidence:.2%})")
            
            # If confidence is low, you could:
            # 1. Keep in 'unknown'
            # 2. Use LLM for better classification
            # 3. Manual review
            
            if confidence < 0.3:
                logger.warning(f"  Low confidence - needs manual review")


async def example_5_targeted_scraping():
    """Example 5: Target specific government portals"""
    logger.info("Example 5: Targeted Portal Scraping")
    
    setup_directories()
    agent = EPCAgent(headless=True)
    
    # Focus on specific portals
    portal_queries = [
        "site:nhai.gov.in tender pdf",
        "site:indianrailways.gov.in project document pdf",
        "site:ntpc.co.in tender specification pdf",
    ]
    
    # Run with custom queries
    for query in portal_queries:
        await agent.run_search_cycle(query)
        
        # Longer delay for respectful scraping
        logger.info("Waiting before next portal...")
        await asyncio.sleep(5)
    
    agent.print_stats()


def example_6_batch_categorization():
    """Example 6: Batch categorize existing PDFs"""
    logger.info("Example 6: Batch Categorization")
    
    from config import DATA_DIR
    import shutil
    
    categorizer = DocumentCategorizer()
    
    # Point to a folder with uncategorized PDFs
    source_folder = Path("./uncategorized_pdfs")  # Your folder
    
    if not source_folder.exists():
        logger.warning(f"Source folder not found: {source_folder}")
        return
    
    for pdf_file in source_folder.glob("*.pdf"):
        logger.info(f"Processing: {pdf_file.name}")
        
        # Classify
        category, confidence = categorizer.classify_document(pdf_file)
        
        # Move to category folder
        dest_folder = DATA_DIR / category
        dest_folder.mkdir(parents=True, exist_ok=True)
        dest_path = dest_folder / pdf_file.name
        
        shutil.copy2(pdf_file, dest_path)
        logger.info(f"  ✓ Copied to {category}/ (confidence: {confidence:.2%})")


async def example_7_continuous_with_monitoring():
    """Example 7: Continuous mode with custom monitoring"""
    logger.info("Example 7: Continuous with Monitoring")
    
    setup_directories()
    agent = EPCAgent(headless=True)
    
    # Custom queries focused on a specific domain
    queries = [
        "power plant epc tender india",
        "substation construction tender",
        "transmission line project india",
    ]
    
    iteration = 0
    target_size_gb = 1.0  # Stop after 1 GB
    
    while True:
        iteration += 1
        logger.info(f"\n🔄 Iteration {iteration}")
        
        # Run one cycle
        for query in queries:
            await agent.run_search_cycle(query)
            await asyncio.sleep(3)
        
        # Check if we've reached target
        stats = agent.downloader.get_stats()
        current_size_gb = stats['total_size_gb']
        
        logger.info(f"Current collection size: {current_size_gb:.2f} GB / {target_size_gb} GB")
        
        if current_size_gb >= target_size_gb:
            logger.info(f"✓ Target size reached!")
            break
        
        # Small break between iterations
        await asyncio.sleep(10)
    
    agent.print_stats()


def main():
    """Run examples"""
    import sys
    
    examples = {
        "1": ("Basic Agent", example_1_basic_agent),
        "2": ("Custom Search", example_2_custom_search),
        "3": ("Direct Download", example_3_direct_download),
        "4": ("Custom Categorization", example_4_custom_categorization),
        "5": ("Targeted Scraping", example_5_targeted_scraping),
        "6": ("Batch Categorization", example_6_batch_categorization),
        "7": ("Continuous with Monitoring", example_7_continuous_with_monitoring),
    }
    
    if len(sys.argv) > 1:
        example_num = sys.argv[1]
        if example_num in examples:
            name, func = examples[example_num]
            logger.info(f"Running Example {example_num}: {name}")
            
            if asyncio.iscoroutinefunction(func):
                asyncio.run(func())
            else:
                func()
        else:
            print(f"Unknown example: {example_num}")
    else:
        print("\nAvailable Examples:")
        print("==================")
        for num, (name, _) in examples.items():
            print(f"  {num}. {name}")
        print("\nUsage: python examples.py <example_number>")
        print("Example: python examples.py 1")


if __name__ == "__main__":
    main()