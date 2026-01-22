# FFmpeg Installation Guide for Windows

FFmpeg is required for audio and video processing in this project.

## Quick Install (Recommended)

### Option 1: Using Chocolatey (Easiest)

If you have Chocolatey installed:
```powershell
choco install ffmpeg
```

### Option 2: Manual Installation

1. **Download FFmpeg**
   - Go to: https://www.gyan.dev/ffmpeg/builds/
   - Download: `ffmpeg-release-essentials.zip`

2. **Extract Files**
   ```powershell
   # Extract to C:\ffmpeg
   Expand-Archive -Path .\ffmpeg-release-essentials.zip -DestinationPath C:\
   Rename-Item C:\ffmpeg-* C:\ffmpeg
   ```

3. **Add to PATH**
   ```powershell
   # Add FFmpeg to system PATH (run as Administrator)
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\ffmpeg\bin", "Machine")
   ```

4. **Restart Terminal**
   Close and reopen your PowerShell terminal

5. **Verify Installation**
   ```powershell
   ffmpeg -version
   ffprobe -version
   ```

## Alternative: ImageIO FFmpeg (Automatic)

MoviePy can download FFmpeg automatically:

```powershell
python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
```

This will download FFmpeg to your Python environment automatically!

## Verify It Works

After installation, test the TTS again:
```powershell
python main.py --test
```

The "Text-to-Speech" component should now show ✓
