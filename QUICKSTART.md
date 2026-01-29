# Quick Start Guide

Get started with the EPC Document Collection Agent in under 5 minutes.

## 🚀 Super Quick Start

### Windows

```cmd
# 1. Open Command Prompt in project folder
# 2. Run the quick start script
start.bat
```

### macOS/Linux

```bash
# 1. Open Terminal in project folder
# 2. Make script executable and run
chmod +x start.sh
./start.sh
```

That's it! The script will:
- ✅ Create virtual environment
- ✅ Install dependencies
- ✅ Setup directories
- ✅ Start collecting documents

## 📋 Manual Quick Start

### 1. Setup (One Time)

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Setup directories
python config.py
```

### 2. Run

```bash
# Start collecting (single iteration)
python agent.py

# Or run continuously
python agent.py --continuous
```

### 3. Monitor

Watch the console for real-time progress:

```
🔍 Searching: india epc tender pdf
Found 20 results
📄 Visiting: https://example.gov.in/tenders
Found 5 PDF links on page
Downloading: tender_document.pdf
✓ Downloaded: tender_document.pdf (234.5 KB)
✅ Successfully processed: tender_document.pdf → roads/
```

### 4. Check Results

```bash
# View downloaded files
ls data/roads/
ls data/railways/
ls data/power/
# etc.

# Check logs
cat logs/epc_agent.log
```

## 🎯 Common Tasks

### Collect Documents for Specific Sector

```bash
# Just roads and highways
python agent.py --queries "nhai tender pdf" "highway construction tender"

# Just power sector
python agent.py --queries "power plant tender pdf" "solar project tender"

# Just railways
python agent.py --queries "railway tender pdf" "metro rail project"
```

### Run in Background

```bash
# Linux/macOS
nohup python agent.py --continuous > output.log 2>&1 &

# Windows (using PowerShell)
Start-Process python -ArgumentList "agent.py --continuous" -WindowStyle Hidden
```

### Stop the Agent

```bash
# Press Ctrl+C in the terminal
# The agent will save its state and show statistics
```

### Resume After Stopping

```bash
# Just run again - it will skip already downloaded files
python agent.py
```

## 📊 Check Progress

### View Statistics

Statistics are printed after each iteration:

```
============================================================
AGENT STATISTICS
============================================================
Searches performed: 24
Pages visited: 156
PDFs found: 89
PDFs downloaded: 45
Total files stored: 45
Total size: 0.87 GB
============================================================
```

### Check Individual Categories

```bash
# Count files in each category
ls -l data/roads/*.pdf | wc -l
ls -l data/railways/*.pdf | wc -l
ls -l data/power/*.pdf | wc -l

# Check total size
du -sh data/
```

## ⚙️ Basic Configuration

### Adjust Download Speed

Edit `config.py`:

```python
# Faster (more aggressive)
SEARCH_DELAY = 1
DELAY_BETWEEN_DOWNLOADS = 0.5

# Slower (more respectful)
SEARCH_DELAY = 5
DELAY_BETWEEN_DOWNLOADS = 2
```

### Change File Size Limits

Edit `config.py`:

```python
MAX_FILE_SIZE_MB = 100  # Increase max size
MIN_FILE_SIZE_KB = 50   # Increase min size
```

### Add Custom Category

Edit `config.py`:

```python
CATEGORIES["ports"] = [
    "port", "harbor", "jetty", "berth", "dock"
]
```

## 🧪 Test Components

### Test Downloader

```bash
python downloader.py "https://example.com/document.pdf"
```

### Test Categorizer

```bash
python categorizer.py path/to/document.pdf
```

### Test Search

```python
from agent import EPCAgent
agent = EPCAgent()
results = agent.search_web("test query")
print(results)
```

## 📚 Examples

Run the included examples:

```bash
# List available examples
python examples.py

# Run specific example
python examples.py 1  # Basic agent
python examples.py 3  # Direct download
python examples.py 4  # Categorization
```

## ❓ FAQ

### How long to collect 1 GB?

Typically 10-50 hours of continuous running, depending on:
- Network speed
- Search query quality
- Server response times

### How to speed up collection?

1. Run multiple instances with different queries
2. Reduce delays in config
3. Increase search results per query

### Why are some PDFs in "unknown"?

The categorizer couldn't confidently classify them. Options:
- Review manually
- Add more keywords
- Upgrade to LLM-based classification

### Can I run multiple agents?

Yes! Just use different queries:

```bash
# Terminal 1
python agent.py --queries "road construction tender"

# Terminal 2
python agent.py --queries "railway tender pdf"
```

### How to avoid duplicates?

The system automatically:
- Tracks downloaded URLs
- Checks file hashes
- Skips duplicates

### Is my data safe?

Yes:
- All data stored locally
- No cloud uploads
- No tracking
- Open source - verify yourself

## 🆘 Quick Troubleshooting

### Problem: Nothing downloads

**Check:**
1. Internet connection
2. Search queries returning results
3. Logs for errors: `cat logs/epc_agent.log`

### Problem: Downloads fail

**Try:**
1. Reduce timeout: `DOWNLOAD_TIMEOUT = 30`
2. Check available disk space
3. Verify PDF URLs are accessible

### Problem: Browser errors

**Fix:**
```bash
# Reinstall Playwright browsers
playwright install --force chromium
```

### Problem: Out of memory

**Solutions:**
1. Reduce `SEARCH_RESULTS_PER_QUERY`
2. Reduce `MAX_PAGES_PER_RESULT`
3. Close other applications
4. Add more RAM

## 📖 Next Steps

1. ✅ **Running?** Great! Let it collect
2. 📊 **Want stats?** Check `logs/epc_agent.log`
3. ⚙️ **Customize?** Read full [README.md](README.md)
4. 🔧 **Extend?** See [ARCHITECTURE.md](ARCHITECTURE.md)
5. 🤖 **Add LLM?** Check `categorizer.py` comments

## 🎓 Learning Path

1. **Day 1**: Run basic agent, understand flow
2. **Day 2**: Customize categories and queries
3. **Day 3**: Explore examples.py
4. **Week 1**: Collect first 1 GB
5. **Week 2**: Add LLM categorization
6. **Month 1**: Build custom processing pipeline

---

**You're ready to go!** 🚀

Run `python agent.py` and start collecting documents.

For detailed documentation, see [README.md](README.md).