"""
Video Creator - Combines images, videos, voiceover, and subtitles
Uses MoviePy to create the final YouTube video
"""

import os
from typing import List, Optional, Dict
# MoviePy 2.x imports
from moviepy import VideoFileClip, ImageClip, AudioFileClip, CompositeVideoClip, concatenate_videoclips, TextClip
import random
import yaml

# Set FFmpeg path for MoviePy
try:
    import imageio_ffmpeg
    os.environ['IMAGEIO_FFMPEG_EXE'] = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    pass


class VideoCreator:
    """Creates YouTube videos from media assets and voiceover"""
    
    def __init__(self, config: dict, output_dir: str = "output"):
        self.config = config
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.resolution = tuple(config['video']['resolution'])
        self.fps = config['video']['fps']
        self.subtitle_enabled = config['video']['subtitle_enabled']
        
        print(f"🎬 Video Creator initialized")
        print(f"   Resolution: {self.resolution[0]}x{self.resolution[1]}")
        print(f"   FPS: {self.fps}")
    
    def create_video(
        self,
        media_files: Dict[str, List[str]],
        audio_path: str,
        subtitle_path: Optional[str] = None,
        output_file: str = "final_video.mp4"
    ) -> Optional[str]:
        """
        Create final video from all components
        
        Args:
            media_files: Dict with 'images' and 'videos' lists
            audio_path: Path to voiceover audio
            subtitle_path: Optional path to SRT subtitle file
            output_file: Output video filename
            
        Returns:
            Path to created video file
        """
        output_path = os.path.join(self.output_dir, output_file)
        
        try:
            print("🎬 Creating video...")
            
            # Load audio to get duration
            audio = AudioFileClip(audio_path)
            total_duration = audio.duration
            print(f"   Audio duration: {total_duration:.1f} seconds")
            
            # Create video clips from images and videos
            video_clips = self._create_video_clips(
                media_files,
                total_duration
            )
            
            if not video_clips:
                print("❌ No video clips created")
                return None
            
            # Concatenate all clips
            print("   Concatenating clips...")
            final_clip = concatenate_videoclips(video_clips, method="compose")
            
            # Ensure video matches audio duration
            if final_clip.duration < total_duration:
                # Loop the video if it's shorter than audio
                factor = int(total_duration / final_clip.duration) + 1
                final_clip = concatenate_videoclips([final_clip] * factor)
            
            # Trim to exact audio duration
            final_clip = final_clip.subclip(0, total_duration)
            
            # Add audio
            print("   Adding voiceover...")
            final_clip = final_clip.set_audio(audio)
            
            # Add subtitles if enabled
            if self.subtitle_enabled and subtitle_path and os.path.exists(subtitle_path):
                print("   Adding subtitles...")
                final_clip = self._add_subtitles(final_clip, subtitle_path)
            
            # Write final video
            print(f"   Rendering video to {output_path}...")
            final_clip.write_videofile(
                output_path,
                fps=self.fps,
                codec='libx264',
                audio_codec='aac',
                preset='medium',
                threads=4,
                logger=None  # Suppress verbose output
            )
            
            # Clean up
            final_clip.close()
            audio.close()
            
            print(f"✅ Video created: {output_path}")
            print(f"   Duration: {total_duration:.1f} seconds")
            
            return output_path
            
        except Exception as e:
            print(f"❌ Error creating video: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_video_clips(
        self,
        media_files: Dict[str, List[str]],
        total_duration: float
    ) -> List[VideoFileClip]:
        """Create video clips from images and videos"""
        clips = []
        
        images = media_files.get('images', [])
        videos = media_files.get('videos', [])
        
        # Configuration
        image_duration = self.config['media']['image_duration']
        video_duration = self.config['media']['video_duration']
        transition = self.config['media']['transition_duration']
        
        # Mix images and videos
        all_media = []
        
        # Add images
        for img_path in images:
            if os.path.exists(img_path):
                all_media.append(('image', img_path, image_duration))
        
        # Add videos
        for vid_path in videos:
            if os.path.exists(vid_path):
                all_media.append(('video', vid_path, video_duration))
        
        # Shuffle for variety
        random.shuffle(all_media)
        
        # Create clips
        current_time = 0
        
        for media_type, media_path, duration in all_media:
            if current_time >= total_duration:
                break
            
            try:
                if media_type == 'image':
                    clip = self._create_image_clip(
                        media_path,
                        duration,
                        transition
                    )
                else:  # video
                    clip = self._create_video_clip(
                        media_path,
                        duration,
                        transition
                    )
                
                if clip:
                    clips.append(clip)
                    current_time += clip.duration
                    
            except Exception as e:
                print(f"⚠️  Error processing {media_path}: {e}")
                continue
        
        return clips
    
    def _create_image_clip(
        self,
        image_path: str,
        duration: float,
        transition: float
    ) -> Optional[ImageClip]:
        """Create a video clip from an image with zoom effect"""
        try:
            # Create image clip
            clip = ImageClip(image_path, duration=duration)
            
            # Resize to fit resolution (maintain aspect ratio)
            clip = clip.resize(height=self.resolution[1])
            
            # Center crop if wider than target
            if clip.w > self.resolution[0]:
                x_center = clip.w / 2
                clip = clip.crop(
                    x_center=x_center,
                    width=self.resolution[0],
                    height=self.resolution[1]
                )
            else:
                # Add black bars if narrower
                clip = clip.on_color(
                    size=self.resolution,
                    color=(0, 0, 0),
                    pos='center'
                )
            
            # Add Ken Burns effect (slow zoom)
            def zoom_effect(get_frame, t):
                frame = get_frame(t)
                zoom_factor = 1 + (t / duration) * 0.1  # 10% zoom over duration
                return frame
            
            # Apply fade in/out (MoviePy 2.x)
            if transition > 0:
                clip = clip.with_effects([("fadein", transition), ("fadeout", transition)])
            
            return clip
            
        except Exception as e:
            print(f"❌ Error creating image clip: {e}")
            return None
    
    def _create_video_clip(
        self,
        video_path: str,
        duration: float,
        transition: float
    ) -> Optional[VideoFileClip]:
        """Create a trimmed video clip"""
        try:
            # Load video
            clip = VideoFileClip(video_path)
            
            # Trim to desired duration
            clip_duration = min(duration, clip.duration)
            clip = clip.subclip(0, clip_duration)
            
            # Resize to fit resolution
            clip = clip.resize(height=self.resolution[1])
            
            # Center crop if wider than target
            if clip.w > self.resolution[0]:
                x_center = clip.w / 2
                clip = clip.crop(
                    x_center=x_center,
                    width=self.resolution[0],
                    height=self.resolution[1]
                )
            else:
                # Add black bars if narrower
                clip = clip.on_color(
                    size=self.resolution,
                    color=(0, 0, 0),
                    pos='center'
                )
            
            # Remove original audio
            clip = clip.without_audio()
            
            # Apply fade in/out (MoviePy 2.x)
            if transition > 0:
                clip = clip.with_effects([("fadein", transition), ("fadeout", transition)])
            
            return clip
            
        except Exception as e:
            print(f"❌ Error creating video clip: {e}")
            return None
    
    def _add_subtitles(
        self,
        video_clip: VideoFileClip,
        subtitle_path: str
    ) -> CompositeVideoClip:
        """Add subtitles to video"""
        try:
            # Parse SRT file
            subtitles = self._parse_srt(subtitle_path)
            
            if not subtitles:
                return video_clip
            
            # Create subtitle clips
            subtitle_clips = []
            
            style = self.config['video']['subtitle_style']
            
            for sub in subtitles:
                txt_clip = TextClip(
                    sub['text'],
                    fontsize=style['fontsize'],
                    color=style['color'],
                    font='Arial-Bold',
                    stroke_color=style['stroke_color'],
                    stroke_width=style['stroke_width'],
                    method='caption',
                    size=(self.resolution[0] - 100, None),
                    align='center'
                )
                
                # Position at bottom
                txt_clip = txt_clip.set_position(('center', self.resolution[1] - 150))
                txt_clip = txt_clip.set_start(sub['start'])
                txt_clip = txt_clip.set_duration(sub['duration'])
                
                subtitle_clips.append(txt_clip)
            
            # Composite video with subtitles
            final = CompositeVideoClip([video_clip] + subtitle_clips)
            
            return final
            
        except Exception as e:
            print(f"⚠️  Error adding subtitles: {e}")
            return video_clip
    
    def _parse_srt(self, srt_path: str) -> List[Dict]:
        """Parse SRT subtitle file"""
        try:
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Split into subtitle blocks
            blocks = content.strip().split('\n\n')
            
            subtitles = []
            
            for block in blocks:
                lines = block.split('\n')
                if len(lines) >= 3:
                    # Parse timestamp
                    time_line = lines[1]
                    start_str, end_str = time_line.split(' --> ')
                    
                    start_sec = self._srt_time_to_seconds(start_str)
                    end_sec = self._srt_time_to_seconds(end_str)
                    
                    # Get text
                    text = ' '.join(lines[2:])
                    
                    subtitles.append({
                        'start': start_sec,
                        'duration': end_sec - start_sec,
                        'text': text
                    })
            
            return subtitles
            
        except Exception as e:
            print(f"❌ Error parsing SRT: {e}")
            return []
    
    def _srt_time_to_seconds(self, time_str: str) -> float:
        """Convert SRT timestamp to seconds"""
        # Format: HH:MM:SS,mmm
        time_str = time_str.replace(',', '.')
        parts = time_str.split(':')
        
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
        
        return hours * 3600 + minutes * 60 + seconds


def main():
    """Test the video creator"""
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    creator = VideoCreator(config)
    
    # Note: This requires actual media files to test
    print("Video creator initialized and ready!")
    print("\nTo test, you need:")
    print("  - Images in data/media/images/")
    print("  - Videos in data/media/videos/")
    print("  - Voiceover audio file")
    print("  - Optional: SRT subtitle file")


if __name__ == "__main__":
    main()
