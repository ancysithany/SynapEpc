
import asyncio
import logging
import sys

# Setup logging before imports to capture startup logs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("crawler.log")
    ]
)

from crawler.engine import Engine

async def main():
    try:
        engine = Engine()
        await engine.start()
    except KeyboardInterrupt:
        print("\nStopping crawler...")
    except Exception as e:
        logging.critical(f"Critical failure: {e}", exc_info=True)

if __name__ == "__main__":
    asyncio.run(main())
