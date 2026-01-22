# 🎥 Automated YouTube Video Generator

An intelligent system that automatically creates and publishes YouTube videos using:
- **RAG (Retrieval Augmented Generation)** with free news APIs
- **Local LLM** via LMStudio for script generation
- **Free media APIs** for images and videos
- **Text-to-Speech** for voiceovers
- **Automated video creation** with MoviePy
- **YouTube API** for publishing (optional)

## ✨ Features

- 📰 **Automated News Fetching** - Pulls latest news from NewsAPI and RSS feeds
- 🤖 **RAG Implementation** - Uses FAISS vector database for semantic search
- 🎬 **Local LLM Integration** - Generates scripts using LMStudio (privacy-first)
- 🖼️ **Free Media Sources** - Fetches royalty-free images from Pexels/Unsplash
- 🎥 **Video Clips** - Downloads free stock videos from Pexels
- 🎙️ **Professional Voiceover** - Uses Microsoft Edge TTS (completely free)
- 📝 **Subtitle Generation** - Automatic SRT subtitles
- 🎨 **Video Composition** - Combines media with transitions and effects
- 📤 **YouTube Upload** - Optional automated publishing

## 🏗️ Architecture

```
News APIs → RAG System → LMStudio → Script
                                      ↓
                          Media APIs → Images/Videos
                                      ↓
                          TTS → Voiceover + Subtitles
                                      ↓
                          MoviePy → Final Video
                                      ↓
                          YouTube API → Published Video
```

## 📋 Prerequisites

### 1. Python 3.8+
Download from [python.org](https://www.python.org/downloads/)

### 2. LMStudio
- Download from [lmstudio.ai](https://lmstudio.ai/)
- Load a model (recommended: Llama 3.2, Mistral, or Phi-3)
- Start the local server (default: http://localhost:1234)

### 3. Free API Keys

#### NewsAPI (Optional but recommended)
- Sign up at [newsapi.org](https://newsapi.org/)
- Free tier: 100 requests/day
- Get API key

#### Pexels (Required for videos, optional for images)
- Sign up at [pexels.com/api](https://www.pexels.com/api/)
- Free unlimited requests
- Get API key

#### Unsplash (Optional - backup image source)
- Sign up at [unsplash.com/developers](https://unsplash.com/developers)
- Free tier: 50 requests/hour
- Get Access Key

### 4. YouTube API (Optional - for automated upload)
- Go to [Google Cloud Console](https://console.cloud.google.com/)
- Create a new project
- Enable YouTube Data API v3
- Create OAuth 2.0 credentials (Desktop app)
- Download `client_secrets.json`

## 🚀 Installation

### Step 1: Clone or Download

```powershell
cd d:\YTGen
```

### Step 2: Create Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and add your API keys:

```env
# Required for news (or uses RSS feeds as fallback)
NEWSAPI_KEY=your_newsapi_key_here

# Required for videos, optional for images
PEXELS_API_KEY=your_pexels_key_here

# Optional - backup image source
UNSPLASH_ACCESS_KEY=your_unsplash_key_here

# LMStudio configuration (default values should work)
LMSTUDIO_API_BASE=http://localhost:1234/v1
LMSTUDIO_MODEL=local-model

# Optional - for YouTube upload
YOUTUBE_CLIENT_SECRETS_FILE=client_secrets.json
```

### Step 5: Start LMStudio

1. Open LMStudio
2. Download and load a model (e.g., "Llama 3.2 3B Instruct")
3. Click "Start Server" (Local Server tab)
4. Verify it's running on `http://localhost:1234`

## 🎯 Usage

### Basic Usage (No YouTube Upload)

```powershell
python main.py
```

This will:
1. Fetch latest news
2. Generate a script about trending topics
3. Download media assets
4. Create voiceover
5. Produce final video
6. Save to `output/video_YYYYMMDD_HHMMSS.mp4`

### Specify a Topic

```powershell
python main.py --topic "artificial intelligence"
```

### Upload to YouTube

```powershell
python main.py --upload
```

First time will open browser for OAuth authentication.

### Use Cached News

```powershell
python main.py --cache
```

Skips news fetching, uses previous data.

### Test All Components

```powershell
python main.py --test
```

Verifies all APIs and connections are working.

### All Options

```powershell
python main.py --topic "space exploration" --upload --cache
```

## 📁 Project Structure

```
YTGen/
├── main.py                 # Main orchestrator
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── .env                    # API keys (create from .env.example)
├── .env.example           # Template for environment variables
├── client_secrets.json    # YouTube OAuth credentials (optional)
│
├── src/                   # Source code
│   ├── __init__.py
│   ├── news_fetcher.py    # News fetching + RAG
│   ├── llm_client.py      # LMStudio integration
│   ├── media_fetcher.py   # Image/video downloading
│   ├── tts_generator.py   # Text-to-speech
│   ├── video_creator.py   # Video composition
│   └── youtube_uploader.py # YouTube API
│
├── data/                  # Generated data
│   ├── media/
│   │   ├── images/       # Downloaded images
│   │   └── videos/       # Downloaded videos
│   ├── audio/            # Generated voiceovers
│   ├── news_index.pkl    # Cached news
│   └── news_index.faiss  # Vector index
│
├── output/               # Final videos
│   ├── video_*.mp4      # Generated videos
│   ├── script_*.txt     # Generated scripts
│   └── ...
│
└── credentials/          # YouTube credentials
    └── token.pickle     # OAuth token (auto-generated)
```

## ⚙️ Configuration

Edit `config.yaml` to customize:

### News Categories

```yaml
news:
  categories:
    - technology
    - science
    - business
  max_articles: 10
```

### Video Settings

```yaml
video:
  resolution: [1920, 1080]
  fps: 30
  subtitle_enabled: true
```

### TTS Voice

```yaml
tts:
  voice: "en-US-AriaNeural"  # Female voice
  # Other options:
  # en-US-GuyNeural (Male)
  # en-GB-SoniaNeural (British Female)
  # en-AU-NatashaNeural (Australian Female)
```

### Media Settings

```yaml
media:
  images_per_video: 5
  videos_per_video: 3
  image_duration: 4  # seconds
  video_duration: 6  # seconds
```

## 🔧 Troubleshooting

### LMStudio Connection Failed

- Verify LMStudio is running
- Check local server is on `http://localhost:1234`
- Load a model in LMStudio
- Try: `curl http://localhost:1234/v1/models`

### No News Fetched

- Check NewsAPI key in `.env`
- Free tier limited to 100 requests/day
- RSS feeds will be used as backup

### No Media Downloaded

- Check Pexels/Unsplash API keys
- Verify keywords in script are searchable
- Check internet connection

### Video Creation Failed

- Ensure media files were downloaded
- Check MoviePy installation: `pip install moviepy --upgrade`
- Verify FFmpeg is installed (comes with MoviePy)

### YouTube Upload Failed

- Complete OAuth setup in Google Cloud Console
- Add yourself as test user in OAuth consent screen
- `client_secrets.json` must be in project root
- Re-run authentication: delete `credentials/token.pickle`

## 🎨 Customization

### Change Video Style

Edit `video_creator.py`:
- Modify transitions
- Add filters/effects
- Change subtitle styling

### Use Different LLM

Edit `.env`:
```env
LMSTUDIO_API_BASE=http://your-llm-server:port/v1
```

Any OpenAI-compatible API works (Ollama, vLLM, etc.)

### Add Background Music

1. Place music file in `data/music.mp3`
2. Edit `video_creator.py` to add background audio
3. Set `background_music: true` in `config.yaml`

### Custom Prompts

Edit `config.yaml` → `llm.system_prompt` to change script style.

## 📊 Performance

Typical execution time on mid-range PC:
- News fetching: 10-30 seconds
- Script generation: 5-15 seconds (depends on LLM)
- Media download: 30-60 seconds
- Voiceover: 10-20 seconds
- Video creation: 60-120 seconds

**Total: ~3-5 minutes per video**

## 🔒 Privacy & Costs

### Completely Free Components
- ✅ LMStudio (local, private)
- ✅ Edge TTS (Microsoft, free tier unlimited)
- ✅ Pexels API (free unlimited)
- ✅ RSS Feeds (no API key needed)

### Free Tier with Limits
- ⚠️ NewsAPI: 100 requests/day
- ⚠️ Unsplash: 50 requests/hour
- ⚠️ YouTube API: 10,000 quota units/day (~6 uploads)

### No Costs
All components use free tiers or open-source tools. No credit card required!

## 🤝 Contributing

Feel free to:
- Add new news sources
- Implement additional video effects
- Improve script templates
- Add new TTS voices
- Enhance subtitle styling

## 📝 License

This project is for educational purposes. Ensure you:
- Comply with each API's terms of service
- Attribute media sources (Pexels, Unsplash)
- Follow YouTube's community guidelines
- Respect news source copyrights

## 🐛 Known Issues

1. **MoviePy warning messages**: Normal, can be ignored
2. **First video slower**: Model loading and downloads
3. **YouTube quota exceeded**: Wait 24 hours or use "private" status
4. **LMStudio timeout**: Increase `max_tokens` in config for longer scripts

## 🆘 Support

For issues:
1. Run `python main.py --test` to diagnose
2. Check all API keys are valid
3. Verify LMStudio is running
4. Review error messages carefully

## 🎓 Learning Resources

- [RAG Tutorial](https://www.pinecone.io/learn/retrieval-augmented-generation/)
- [LMStudio Documentation](https://lmstudio.ai/docs)
- [MoviePy Documentation](https://zulko.github.io/moviepy/)
- [YouTube API Guide](https://developers.google.com/youtube/v3)

## 🚀 Future Enhancements

Potential additions:
- [ ] Multiple voice support (interviews style)
- [ ] Background music library
- [ ] Automated thumbnail generation
- [ ] Video series scheduling
- [ ] Analytics tracking
- [ ] A/B testing titles
- [ ] Multi-language support

---

**Made with ❤️ for automated content creation**

Start creating videos now:
```powershell
python main.py --topic "your favorite topic"
```
