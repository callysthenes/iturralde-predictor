# Iturralde Market Predictor 📊

An AI-powered stock market prediction system that automatically monitors YouTube channels for financial analyst commentary, extracts trading recommendations using DeepSeek AI, and provides real-time market data via Alpha Vantage.

![Dashboard Preview](https://img.shields.io/badge/Status-Active-success)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/React-18-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688)

## ✨ Features

- **🎥 Automatic Video Monitoring**: Scans configured YouTube channels for financial analyst videos
- **📝 AI-Powered Extraction**: Uses DeepSeek AI to extract structured trading signals from transcripts
- **📊 Live Market Data**: Integrates Alpha Vantage API for real-time stock price tracking
- **🔍 Manual Video Selection**: Choose specific videos to process via the Scanner tab
- **⚙️ Configurable AI Prompts**: Customize the DeepSeek extraction prompt via the Config tab
- **📈 Market Inspector**: Lookup any ticker symbol and view its price evolution
- **🎯 Signal Dashboard**: View all extracted predictions with confidence scores and rationale

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/iturralde-predictor.git
cd iturralde-predictor
```

### 2. Configure API Keys

Copy the example environment file and add your API keys:

```bash
cp .env.example .env
```

Edit `.env` and replace the placeholder values:

```bash
# DeepSeek API Configuration
# Get your API key from: https://platform.deepseek.com/
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# Alpha Vantage API Configuration  
# Get your free API key from: https://www.alphavantage.co/support/#api-key
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here

# YouTube Channels to Monitor (comma-separated)
YOUTUBE_CHANNELS=https://www.youtube.com/@YourChannel/videos,https://www.youtube.com/@AnotherChannel/videos
```

#### Where to Get API Keys:

- **DeepSeek API**: Sign up at [https://platform.deepseek.com/](https://platform.deepseek.com/) and create an API key
- **Alpha Vantage API**: Get a free API key at [https://www.alphavantage.co/support/#api-key](https://www.alphavantage.co/support/#api-key)

### 3. Install Dependencies

#### Backend Setup

```bash
cd iturralde_app/backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Frontend Setup

```bash
cd ../frontend
npm install
```

### 4. Initialize Database

```bash
cd ../backend
source venv/bin/activate
python -c "from database import init_db; init_db()"
```

### 5. Run the Application

#### Option A: Using the Run Script (Recommended)

From the project root:

```bash
chmod +x run.sh
./run.sh
```

#### Option B: Manual Start

**Terminal 1 - Backend:**
```bash
cd iturralde_app/backend
source venv/bin/activate
uvicorn server:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd iturralde_app/frontend
npm run dev
```

### 6. Access the Application

- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

## 📖 Usage Guide

### Dashboard Tab
View all extracted trading signals with:
- Date and ticker information
- Action (BUY/SELL/HOLD)
- Entry, target, and stop-loss prices
- Confidence scores
- Click any row to view historical price data

### Market Inspector (Right Panel)
- Enter any stock ticker symbol (e.g., IBM, AAPL, TSLA)
- View 100 days of historical price evolution
- Click on prediction rows to auto-fill the inspector with that ticker

### Scanner Tab
1. Click "Refresh Feed" to fetch latest videos from configured YouTube channels
2. Select videos you want to process
3. Click "Process Selected" to queue them for analysis
4. Processed predictions will appear in the Dashboard

### Config Tab
- View and modify the DeepSeek AI extraction prompt
- Customize how the AI interprets financial commentary
- Click "Save Configuration" to persist changes

## 🛠️ Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **DeepSeek AI**: LLM for structured data extraction
- **yt-dlp**: YouTube video/transcript fetching
- **youtube-transcript-api**: Transcript extraction
- **yfinance**: Yahoo Finance integration (fallback)
- **SQLite**: Lightweight database
- **Whisper** (optional): Audio transcription fallback

### Frontend
- **React 18**: UI framework
- **Vite**: Build tool and dev server
- **Recharts**: Data visualization
- **Framer Motion**: Animations
- **Axios**: HTTP client
- **Lucide React**: Icon library

## 📁 Project Structure

```
iturralde/
├── .env                        # API keys (not in git)
├── .env.example                # Template for API configuration
├── .gitignore                  # Git ignore rules
├── README.md                   # This file
├── run.sh                      # Startup script
└── iturralde_app/
    ├── backend/
    │   ├── server.py           # FastAPI application
    │   ├── scraper.py          # YouTube video fetcher
    │   ├── extractor.py        # DeepSeek AI integration
    │   ├── database.py         # SQLite operations
    │   ├── requirements.txt    # Python dependencies
    │   └── venv/               # Python virtual environment
    └── frontend/
        ├── src/
        │   ├── App.jsx         # Main React component
        │   ├── App.css         # Styles
        │   └── main.jsx        # Entry point
        ├── package.json        # Node dependencies
        └── index.html          # HTML template
```

## 🔧 Configuration

### Environment Variables

All sensitive configuration is managed via the `.env` file:

| Variable | Description | Required |
|----------|-------------|----------|
| `DEEPSEEK_API_KEY` | DeepSeek AI API key | Yes |
| `ALPHA_VANTAGE_API_KEY` | Alpha Vantage API key | Yes |
| `YOUTUBE_CHANNELS` | Comma-separated YouTube channel URLs | Yes |

### Adding More YouTube Channels

Edit your `.env` file:

```bash
YOUTUBE_CHANNELS=https://www.youtube.com/@Channel1/videos,https://www.youtube.com/@Channel2/videos,https://www.youtube.com/@Channel3/videos
```

## 🐛 Troubleshooting

### "No transcript found" errors
- Some videos don't have automatic captions
- The system will attempt to use Whisper for audio transcription (slower)
- Install ffmpeg for Whisper support: `sudo apt install ffmpeg`

### Alpha Vantage rate limits
- Free tier: 25 requests/day
- Consider upgrading or caching results

### Port already in use
Kill existing processes:
```bash
pkill -f uvicorn
pkill -f vite
```

## 📝 License

MIT License - feel free to use this project for your own purposes.

## 🙏 Acknowledgments

- DeepSeek for the powerful LLM API
- Alpha Vantage for market data
- yt-dlp community for YouTube access

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## ⚠️ Disclaimer

This tool is for educational and research purposes only. Trading decisions should not be made solely based on AI-extracted predictions. Always do your own research and consult with a financial advisor before making investment decisions.

---

**Built with ❤️ for financial data enthusiasts**
