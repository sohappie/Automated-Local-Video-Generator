# 🚀 Quick Start Guide

Get your first video in 5 minutes!

## Step 1: Install Python Dependencies (2 min)

```powershell
# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Get Free API Keys (3 min)

### NewsAPI (Optional - for better news)
1. Go to https://newsapi.org/register
2. Sign up (free)
3. Copy your API key

### Pexels (Required - for images/videos)
1. Go to https://www.pexels.com/api/
2. Click "Get Started"
3. Copy your API key

## Step 3: Configure .env File (1 min)

```powershell
# Copy the example file
Copy-Item .env.example .env

# Edit .env and add your keys
notepad .env
```

Add your keys:
```
NEWSAPI_KEY=paste_your_key_here
PEXELS_API_KEY=paste_your_key_here
```

## Step 4: Start LMStudio (2 min)

1. Download LMStudio from https://lmstudio.ai/
2. Install and open it
3. Download a model:
   - Click "Search" 
   - Search for "llama-3.2-3b-instruct"
   - Download the Q4 version (smaller, faster)
4. Load the model:
   - Go to "Local Server" tab
   - Select the downloaded model
   - Click "Start Server"
5. Verify it's running (should show green indicator)

## Step 5: Generate Your First Video! (3-5 min)

```powershell
# Test everything is working
python main.py --test

# Generate a video about AI
python main.py --topic "artificial intelligence"
```

Wait 3-5 minutes... Done! 🎉

Your video will be in: `output/video_YYYYMMDD_HHMMSS.mp4`

## What If Something Goes Wrong?

### "No articles fetched"
- Check your NewsAPI key in .env
- Or skip it - RSS feeds will be used automatically

### "LMStudio connection failed"
- Make sure LMStudio is open
- Click "Start Server" in the Local Server tab
- Wait for green "Server Running" indicator

### "No media files downloaded"
- Check your Pexels API key in .env
- Make sure you have internet connection
- Try a different topic (some keywords may not have results)

### "ModuleNotFoundError"
```powershell
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## Next Steps

✅ Generate more videos:
```powershell
python main.py --topic "space exploration"
python main.py --topic "electric vehicles"
python main.py --topic "climate tech"
```

✅ Customize your videos:
- Edit `config.yaml` to change video settings
- Change TTS voice, video resolution, subtitle style
- Adjust how many images/videos per video

✅ Upload to YouTube:
- Follow YouTube setup in README.md
- Add `--upload` flag: `python main.py --upload`

## Tips for Best Results

🎯 **Choose specific topics**: "quantum computing" is better than "technology"

🎬 **Review the script**: Scripts are saved in `output/script_*.txt`

🔄 **Use cache for testing**: `python main.py --cache` reuses news data

📊 **Check component status**: `python main.py --test` shows what's working

## Common Use Cases

### Daily Tech News Video
```powershell
# Let it pick trending topics automatically
python main.py
```

### Specific Topic Deep Dive
```powershell
python main.py --topic "blockchain technology"
```

### Quick Test Without Re-fetching News
```powershell
python main.py --cache --topic "renewable energy"
```

### Full Pipeline with Upload
```powershell
python main.py --topic "AI breakthroughs" --upload
```

## Recommended First Topics

Try these for great results:
- "artificial intelligence breakthroughs"
- "space exploration news"
- "electric vehicle technology"
- "renewable energy innovations"
- "quantum computing advances"
- "robotics and automation"
- "cybersecurity trends"

## Need Help?

1. Read the full README.md
2. Run `python main.py --test` to diagnose issues
3. Check that all API keys are set correctly
4. Verify LMStudio is running

## Success! 🎉

You should now have:
- ✅ A working video generator
- ✅ Your first AI-generated video
- ✅ All components tested and ready

Time to create amazing content! 🚀
