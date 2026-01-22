"""
Main orchestrator for YouTube Video Generator
Coordinates the entire pipeline from news fetching to video upload
"""

import os
import sys

# Configure FFmpeg before any other imports
try:
    import imageio_ffmpeg
    ffmpeg_dir = os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe())
    os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')
except Exception:
    pass

import argparse
from datetime import datetime
from typing import Optional
import yaml
from dotenv import load_dotenv
from colorama import init, Fore, Style

# Import all components
from src.news_fetcher import NewsRAG
from src.llm_client import LMStudioClient
from src.media_fetcher import MediaFetcher
from src.tts_generator import TTSGenerator
from src.video_creator import VideoCreator
from src.youtube_uploader import YouTubeUploader

# Initialize colorama for Windows
init()

load_dotenv()


class YouTubeVideoGenerator:
    """Main orchestrator for the YouTube video generation pipeline"""
    
    def __init__(self, config_path: str = "config.yaml"):
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize components
        self.news_rag = NewsRAG(self.config)
        self.llm_client = LMStudioClient(self.config)
        self.media_fetcher = MediaFetcher()
        self.tts_generator = TTSGenerator(self.config)
        self.video_creator = VideoCreator(self.config)
        self.youtube_uploader = YouTubeUploader(self.config)
        
        print(f"\n{Fore.GREEN}🚀 YouTube Video Generator Initialized{Style.RESET_ALL}\n")
    
    def generate_video(
        self,
        topic: Optional[str] = None,
        upload: bool = False,
        use_cache: bool = False
    ) -> Optional[str]:
        """
        Run the complete video generation pipeline
        
        Args:
            topic: Optional specific topic/angle for the video
            upload: Whether to upload to YouTube
            use_cache: Whether to use cached news (skip fetching)
            
        Returns:
            Path to generated video file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        try:
            # Step 1: Fetch and index news
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}STEP 1: Fetching Latest News{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
            
            if use_cache and os.path.exists("data/news_index.pkl"):
                print("📂 Loading cached news...")
                self.news_rag.load_index()
            else:
                articles = self.news_rag.fetch_all_news()
                
                if not articles:
                    print(f"{Fore.RED}❌ No articles fetched. Check your API keys.{Style.RESET_ALL}")
                    return None
                
                self.news_rag.build_index()
                self.news_rag.save_index()
            
            # Get top articles
            if topic:
                print(f"\n🎯 Searching for articles about: {topic}")
                top_articles = self.news_rag.search(topic, top_k=5)
            else:
                # Use trending topics
                topics = self.news_rag.get_trending_topics()
                if topics:
                    topic = topics[0]
                    print(f"\n📈 Trending topic detected: {topic}")
                    top_articles = self.news_rag.search(topic, top_k=5)
                else:
                    top_articles = self.news_rag.articles[:5]
            
            print(f"\n📰 Selected {len(top_articles)} articles for video")
            
            # Step 2: Generate script with LLM
            print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}STEP 2: Generating Script{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
            
            # Test LMStudio connection
            if not self.llm_client.test_connection():
                print(f"{Fore.YELLOW}⚠️  LMStudio not available, using fallback script{Style.RESET_ALL}")
            
            script_data = self.llm_client.generate_script(
                top_articles,
                topic=topic,
                target_duration=90
            )
            
            print(f"\n{Fore.GREEN}✅ Script generated:{Style.RESET_ALL}")
            print(f"   Title: {script_data['title']}")
            print(f"   Keywords: {script_data['keywords']}")
            print(f"   Word count: {len(script_data['script'].split())} words")
            
            # Save script
            script_file = f"output/script_{timestamp}.txt"
            os.makedirs("output", exist_ok=True)
            with open(script_file, 'w', encoding='utf-8') as f:
                f.write(f"TITLE: {script_data['title']}\n\n")
                f.write(f"KEYWORDS: {script_data['keywords']}\n\n")
                f.write(f"SCRIPT:\n{script_data['script']}")
            print(f"   Saved to: {script_file}")
            
            # Step 3: Fetch media
            print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}STEP 3: Fetching Media Assets{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
            
            media_files = self.media_fetcher.fetch_media_for_script(
                script_data['keywords'],
                num_images=self.config['media']['images_per_video'],
                num_videos=self.config['media']['videos_per_video']
            )
            
            if not media_files['images'] and not media_files['videos']:
                print(f"{Fore.RED}❌ No media files downloaded. Check API keys.{Style.RESET_ALL}")
                return None
            
            # Step 4: Generate voiceover
            print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}STEP 4: Generating Voiceover{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
            
            audio_path = self.tts_generator.generate_audio(
                script_data['script'],
                f"voiceover_{timestamp}.mp3"
            )
            
            if not audio_path:
                print(f"{Fore.RED}❌ Failed to generate voiceover{Style.RESET_ALL}")
                return None
            
            # Generate subtitles
            subtitle_path = self.tts_generator.generate_subtitles(
                script_data['script'],
                audio_path,
                f"subtitles_{timestamp}.srt"
            )
            
            # Step 5: Create video
            print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}STEP 5: Creating Video{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
            
            video_path = self.video_creator.create_video(
                media_files,
                audio_path,
                subtitle_path,
                f"video_{timestamp}.mp4"
            )
            
            if not video_path:
                print(f"{Fore.RED}❌ Failed to create video{Style.RESET_ALL}")
                return None
            
            print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.GREEN}✅ VIDEO GENERATION COMPLETE!{Style.RESET_ALL}")
            print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
            print(f"\n📹 Video file: {video_path}")
            
            # Step 6: Upload to YouTube (optional)
            if upload:
                print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}STEP 6: Uploading to YouTube{Style.RESET_ALL}")
                print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
                
                if self.youtube_uploader.authenticate():
                    video_id = self.youtube_uploader.upload_with_config(
                        video_path,
                        script_data
                    )
                    
                    if video_id:
                        print(f"\n{Fore.GREEN}🎉 Video uploaded to YouTube!{Style.RESET_ALL}")
                        print(f"   Video ID: {video_id}")
                        print(f"   URL: https://www.youtube.com/watch?v={video_id}")
                else:
                    print(f"{Fore.YELLOW}⚠️  YouTube authentication failed{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.YELLOW}ℹ️  Skipping YouTube upload (use --upload flag to enable){Style.RESET_ALL}")
            
            return video_path
            
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}⚠️  Process interrupted by user{Style.RESET_ALL}")
            return None
        except Exception as e:
            print(f"\n{Fore.RED}❌ Error in pipeline: {e}{Style.RESET_ALL}")
            import traceback
            traceback.print_exc()
            return None
    
    def test_components(self):
        """Test all components individually"""
        print(f"{Fore.CYAN}🔧 Testing Components...{Style.RESET_ALL}\n")
        
        # Test LMStudio
        print("1. Testing LMStudio connection...")
        lm_ok = self.llm_client.test_connection()
        
        # Test news fetching
        print("\n2. Testing news fetching...")
        try:
            articles = self.news_rag.fetch_all_news()
            print(f"   ✓ Fetched {len(articles)} articles")
            news_ok = len(articles) > 0
        except Exception as e:
            print(f"   ✗ Failed: {e}")
            news_ok = False
        
        # Test media APIs
        print("\n3. Testing media APIs...")
        pexels_ok = bool(os.getenv('PEXELS_API_KEY'))
        unsplash_ok = bool(os.getenv('UNSPLASH_ACCESS_KEY'))
        print(f"   Pexels API: {'✓' if pexels_ok else '✗'}")
        print(f"   Unsplash API: {'✓' if unsplash_ok else '✗'}")
        
        # Test TTS
        print("\n4. Testing TTS...")
        try:
            test_audio = self.tts_generator.generate_audio(
                "This is a test.",
                "test_audio.mp3"
            )
            tts_ok = test_audio is not None and os.path.exists(test_audio)
            if test_audio and os.path.exists(test_audio):
                # Clean up test file
                try:
                    os.remove(test_audio)
                except:
                    pass
            print(f"   ✓ TTS working")
        except Exception as e:
            print(f"   ✗ Failed: {e}")
            tts_ok = False
        
        # Summary
        print(f"\n{Fore.CYAN}{'='*40}{Style.RESET_ALL}")
        print(f"Component Status:")
        print(f"  LMStudio: {Fore.GREEN + '✓' if lm_ok else Fore.RED + '✗'}{Style.RESET_ALL}")
        print(f"  News API: {Fore.GREEN + '✓' if news_ok else Fore.RED + '✗'}{Style.RESET_ALL}")
        print(f"  Media APIs: {Fore.GREEN + '✓' if (pexels_ok or unsplash_ok) else Fore.RED + '✗'}{Style.RESET_ALL}")
        print(f"  Text-to-Speech: {Fore.GREEN + '✓' if tts_ok else Fore.RED + '✗'}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*40}{Style.RESET_ALL}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Automated YouTube Video Generator with RAG and LLM'
    )
    
    parser.add_argument(
        '--topic',
        type=str,
        help='Specific topic or angle for the video'
    )
    
    parser.add_argument(
        '--upload',
        action='store_true',
        help='Upload video to YouTube after generation'
    )
    
    parser.add_argument(
        '--cache',
        action='store_true',
        help='Use cached news (skip fetching)'
    )
    
    parser.add_argument(
        '--test',
        action='store_true',
        help='Test all components without generating video'
    )
    
    args = parser.parse_args()
    
    # Print header
    print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}  🎥 AUTOMATED YOUTUBE VIDEO GENERATOR{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
    
    # Initialize generator
    try:
        generator = YouTubeVideoGenerator()
    except FileNotFoundError:
        print(f"{Fore.RED}❌ config.yaml not found!{Style.RESET_ALL}")
        print("   Run this script from the project root directory.")
        sys.exit(1)
    
    # Test mode
    if args.test:
        generator.test_components()
        return
    
    # Generate video
    video_path = generator.generate_video(
        topic=args.topic,
        upload=args.upload,
        use_cache=args.cache
    )
    
    if video_path:
        print(f"\n{Fore.GREEN}🎉 Success! Video saved to: {video_path}{Style.RESET_ALL}\n")
    else:
        print(f"\n{Fore.RED}❌ Video generation failed{Style.RESET_ALL}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
