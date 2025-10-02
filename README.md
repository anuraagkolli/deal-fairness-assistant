# Deal Fairness Browser Assistant

A browser extension that analyzes product prices on eBay in real-time using AI to determine if a deal is good, fair, or bad.

## What It Does

- **Real-time Analysis**: Click "Check deal" on any eBay product page to get instant price analysis
- **AI-Powered Judgments**: Uses OpenAI GPT to evaluate deals based on extracted product information
- **Dynamic Results**: Analysis changes based on the actual product and price on each page
- **Clean Interface**: Minimal overlay that appears only on product pages

## Technologies

- **Backend**: FastAPI (Python) with BeautifulSoup for HTML parsing
- **Frontend**: Chrome/Edge Manifest V3 extension with Shadow DOM
- **AI**: OpenAI GPT-4o-mini for deal analysis
- **Deployment**: Docker-ready with environment variable configuration

## Architecture

```
Extension → FastAPI → BeautifulSoup → OpenAI → Analysis Overlay
```

The extension captures page HTML, sends it to the FastAPI backend, which extracts product details using BeautifulSoup, sends the data to OpenAI for analysis, and returns a verdict (GOOD/FAIR/BAD) with reasoning.

## Environment Variables

```bash
OPENAI_API_KEY=your-openai-api-key
API_KEY=dev-key-change-me
```

## Project Structure

```
apps/
├── api/           # FastAPI backend
└── extension/     # Chrome extension
```