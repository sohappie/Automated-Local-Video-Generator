"""
Text-to-Speech Generator using Microsoft Edge TTS (Free)
Converts script text to voiceover audio
"""

import os
import asyncio
from typing import Optional, List
import edge_tts
import yaml

# Configure FFmpeg for pydub before importing
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    os.environ['PATH'] = os.path.dirname(ffmpeg_exe) + os.pathsep + os.environ.get('PATH', '')
except Exception as e:
    print(f"Warning: Could not configure FFmpeg: {e}")

from pydub import AudioSegment


class TTSGenerator:
    """Generate voiceover audio from text using Edge TTS"""
    
    def __init__(self, config: dict, output_dir: str = "data/audio"):
        self.config = config
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.voice = config['tts']['voice']
        self.rate = config['tts']['rate']
        self.pitch = config['tts']['pitch']
        
        print(f"🎤 TTS Generator initialized with voice: {self.voice}")
    
    async def generate_audio_async(
        self,
        text: str,
        output_file: str = "voiceover.mp3"
    ) -> Optional[str]:
        """
        Generate audio from text asynchronously
        
        Args:
            text: Script text to convert to speech
            output_file: Output filename
            
        Returns:
            Path to generated audio file
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        try:
            print(f"🎙️  Generating voiceover...")
            
            # Create TTS communicator
            communicate = edge_tts.Communicate(
                text,
                voice=self.voice,
                rate=self.rate,
                pitch=self.pitch
            )
            
            # Save to file
            await communicate.save(output_path)
            
            # Get audio duration (skip if FFmpeg not available)
            try:
                audio = AudioSegment.from_mp3(output_path)
                duration = len(audio) / 1000.0  # Convert to seconds
                print(f"✅ Voiceover generated: {output_path}")
                print(f"   Duration: {duration:.1f} seconds")
            except Exception:
                # FFmpeg not available, but file was created
                print(f"✅ Voiceover generated: {output_path}")
                print(f"   (Duration check skipped - FFmpeg not configured)")
            
            return output_path
            
        except Exception as e:
            print(f"❌ Error generating voiceover: {e}")
            return None
    
    def generate_audio(
        self,
        text: str,
        output_file: str = "voiceover.mp3"
    ) -> Optional[str]:
        """Synchronous wrapper for generate_audio_async"""
        return asyncio.run(self.generate_audio_async(text, output_file))
    
    async def list_voices_async(self) -> List[dict]:
        """List all available voices"""
        voices = await edge_tts.list_voices()
        return voices
    
    def list_voices(self, language: str = "en") -> List[dict]:
        """
        List available voices for a language
        
        Args:
            language: Language code (e.g., 'en', 'es', 'fr')
            
        Returns:
            List of voice dictionaries
        """
        all_voices = asyncio.run(self.list_voices_async())
        
        # Filter by language
        filtered = [
            v for v in all_voices
            if v['Locale'].startswith(language)
        ]
        
        return filtered
    
    def get_audio_duration(self, audio_path: str) -> float:
        """Get duration of audio file in seconds"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0
        except Exception as e:
            print(f"❌ Error getting audio duration: {e}")
            return 0.0
    
    def generate_with_pauses(
        self,
        paragraphs: List[str],
        pause_duration: float = 0.5,
        output_file: str = "voiceover.mp3"
    ) -> Optional[str]:
        """
        Generate audio with pauses between paragraphs
        
        Args:
            paragraphs: List of text paragraphs
            pause_duration: Pause duration in seconds between paragraphs
            output_file: Output filename
            
        Returns:
            Path to generated audio file
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        try:
            print(f"🎙️  Generating voiceover with pauses...")
            
            # Generate audio for each paragraph
            audio_segments = []
            pause = AudioSegment.silent(duration=int(pause_duration * 1000))
            
            for i, paragraph in enumerate(paragraphs):
                if not paragraph.strip():
                    continue
                
                # Generate audio for this paragraph
                temp_file = os.path.join(self.output_dir, f"temp_{i}.mp3")
                asyncio.run(self.generate_audio_async(paragraph, f"temp_{i}.mp3"))
                
                # Load and add to segments
                if os.path.exists(temp_file):
                    audio = AudioSegment.from_mp3(temp_file)
                    audio_segments.append(audio)
                    audio_segments.append(pause)
                    
                    # Clean up temp file
                    os.remove(temp_file)
            
            # Combine all segments
            if audio_segments:
                final_audio = audio_segments[0]
                for segment in audio_segments[1:]:
                    final_audio += segment
                
                # Export
                final_audio.export(output_path, format="mp3")
                
                duration = len(final_audio) / 1000.0
                print(f"✅ Voiceover with pauses generated")
                print(f"   Duration: {duration:.1f} seconds")
                
                return output_path
            
            return None
            
        except Exception as e:
            print(f"❌ Error generating voiceover with pauses: {e}")
            return None
    
    def generate_subtitles(
        self,
        text: str,
        audio_path: str,
        output_file: str = "subtitles.srt"
    ) -> Optional[str]:
        """
        Generate simple SRT subtitles from text
        (Simple word-level timing based on audio duration)
        
        Args:
            text: Full script text
            audio_path: Path to audio file for timing
            output_file: Output SRT filename
            
        Returns:
            Path to SRT file
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        try:
            # Get audio duration
            duration = self.get_audio_duration(audio_path)
            if duration == 0:
                return None
            
            # Split text into sentences
            import re
            sentences = re.split(r'[.!?]+', text)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            if not sentences:
                return None
            
            # Calculate timing per sentence
            time_per_sentence = duration / len(sentences)
            
            # Generate SRT
            srt_content = []
            current_time = 0.0
            
            for i, sentence in enumerate(sentences, 1):
                start_time = current_time
                end_time = current_time + time_per_sentence
                
                # Format timestamps (HH:MM:SS,mmm)
                start_str = self._format_srt_time(start_time)
                end_str = self._format_srt_time(end_time)
                
                srt_content.append(f"{i}")
                srt_content.append(f"{start_str} --> {end_str}")
                srt_content.append(sentence)
                srt_content.append("")  # Empty line
                
                current_time = end_time
            
            # Write SRT file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(srt_content))
            
            print(f"✅ Subtitles generated: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ Error generating subtitles: {e}")
            return None
    
    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds to SRT timestamp format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def main():
    """Test the TTS generator"""
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    tts = TTSGenerator(config)
    
    # Test voice listing
    print("🎤 Available English voices:")
    voices = tts.list_voices('en')
    for i, voice in enumerate(voices[:5], 1):  # Show first 5
        print(f"  {i}. {voice['ShortName']} - {voice['Gender']}")
    
    # Test audio generation
    sample_text = """
    Welcome to our technology news update. 
    Today we're covering the latest breakthroughs in artificial intelligence.
    These developments are reshaping how we interact with technology.
    Stay tuned for more insights!
    """
    
    print("\n📢 Generating sample voiceover...")
    audio_path = tts.generate_audio(sample_text.strip(), "test_voiceover.mp3")
    
    if audio_path:
        duration = tts.get_audio_duration(audio_path)
        print(f"✅ Test successful! Duration: {duration:.1f} seconds")
        
        # Generate subtitles
        srt_path = tts.generate_subtitles(sample_text.strip(), audio_path, "test_subtitles.srt")
        if srt_path:
            print(f"✅ Subtitles generated: {srt_path}")


if __name__ == "__main__":
    main()
