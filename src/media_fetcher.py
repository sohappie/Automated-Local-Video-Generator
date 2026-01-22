"""
Media Fetcher - Downloads free images and videos from Pexels and Unsplash
"""

import os
import requests
from typing import List, Dict, Optional
from dotenv import load_dotenv
import time
import random

load_dotenv()


class MediaFetcher:
    """Fetches free stock photos and videos for YouTube videos"""
    
    def __init__(self, output_dir: str = "data/media"):
        self.output_dir = output_dir
        os.makedirs(f"{output_dir}/images", exist_ok=True)
        os.makedirs(f"{output_dir}/videos", exist_ok=True)
        
        self.pexels_api_key = os.getenv('PEXELS_API_KEY')
        self.unsplash_access_key = os.getenv('UNSPLASH_ACCESS_KEY')
        
        self.pexels_headers = {
            'Authorization': self.pexels_api_key
        } if self.pexels_api_key else None
        
        print(f"📸 Media fetcher initialized")
        if not self.pexels_api_key:
            print("⚠️  Pexels API key not set (videos will not be available)")
        if not self.unsplash_access_key:
            print("⚠️  Unsplash API key not set (alternative image source)")
    
    def search_images_pexels(self, query: str, per_page: int = 10) -> List[Dict]:
        """Search for images on Pexels"""
        if not self.pexels_api_key:
            return []
        
        url = "https://api.pexels.com/v1/search"
        params = {
            'query': query,
            'per_page': per_page,
            'orientation': 'landscape'
        }
        
        try:
            response = requests.get(
                url,
                headers=self.pexels_headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            images = []
            for photo in data.get('photos', []):
                images.append({
                    'id': photo['id'],
                    'url': photo['src']['large'],  # High quality
                    'photographer': photo['photographer'],
                    'source': 'pexels',
                    'width': photo['width'],
                    'height': photo['height']
                })
            
            return images
        except Exception as e:
            print(f"❌ Error fetching images from Pexels: {e}")
            return []
    
    def search_images_unsplash(self, query: str, per_page: int = 10) -> List[Dict]:
        """Search for images on Unsplash"""
        if not self.unsplash_access_key:
            return []
        
        url = "https://api.unsplash.com/search/photos"
        headers = {
            'Authorization': f'Client-ID {self.unsplash_access_key}'
        }
        params = {
            'query': query,
            'per_page': per_page,
            'orientation': 'landscape'
        }
        
        try:
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            images = []
            for photo in data.get('results', []):
                images.append({
                    'id': photo['id'],
                    'url': photo['urls']['regular'],
                    'photographer': photo['user']['name'],
                    'source': 'unsplash',
                    'width': photo['width'],
                    'height': photo['height']
                })
            
            return images
        except Exception as e:
            print(f"❌ Error fetching images from Unsplash: {e}")
            return []
    
    def search_videos_pexels(self, query: str, per_page: int = 5) -> List[Dict]:
        """Search for videos on Pexels"""
        if not self.pexels_api_key:
            return []
        
        url = "https://api.pexels.com/videos/search"
        params = {
            'query': query,
            'per_page': per_page,
            'orientation': 'landscape'
        }
        
        try:
            response = requests.get(
                url,
                headers=self.pexels_headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            videos = []
            for video in data.get('videos', []):
                # Get HD video file
                video_files = video.get('video_files', [])
                hd_file = None
                
                for vf in video_files:
                    if vf.get('quality') == 'hd' and vf.get('width') == 1920:
                        hd_file = vf
                        break
                
                # Fallback to first file
                if not hd_file and video_files:
                    hd_file = video_files[0]
                
                if hd_file:
                    videos.append({
                        'id': video['id'],
                        'url': hd_file['link'],
                        'width': hd_file.get('width', 1920),
                        'height': hd_file.get('height', 1080),
                        'duration': video.get('duration', 10),
                        'photographer': video['user']['name'],
                        'source': 'pexels'
                    })
            
            return videos
        except Exception as e:
            print(f"❌ Error fetching videos from Pexels: {e}")
            return []
    
    def download_file(self, url: str, filename: str) -> Optional[str]:
        """Download a file from URL"""
        try:
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return filepath
        except Exception as e:
            print(f"❌ Error downloading {filename}: {e}")
            return None
    
    def fetch_media_for_script(
        self,
        keywords: str,
        num_images: int = 5,
        num_videos: int = 3
    ) -> Dict[str, List[str]]:
        """
        Fetch images and videos based on script keywords
        
        Args:
            keywords: Comma-separated keywords from script
            num_images: Number of images to download
            num_videos: Number of videos to download
            
        Returns:
            Dict with 'images' and 'videos' lists of file paths
        """
        keyword_list = [k.strip() for k in keywords.split(',')]
        
        print(f"🔍 Searching media for keywords: {keyword_list}")
        
        # Collect images from multiple keywords
        all_images = []
        for keyword in keyword_list[:3]:  # Use first 3 keywords
            print(f"   Searching images for: {keyword}")
            
            # Try Pexels first
            pexels_images = self.search_images_pexels(keyword, per_page=5)
            all_images.extend(pexels_images)
            
            # Try Unsplash if needed
            if len(all_images) < num_images:
                unsplash_images = self.search_images_unsplash(keyword, per_page=5)
                all_images.extend(unsplash_images)
            
            time.sleep(0.5)  # Rate limiting
        
        # Collect videos
        all_videos = []
        for keyword in keyword_list[:2]:  # Use first 2 keywords for videos
            print(f"   Searching videos for: {keyword}")
            videos = self.search_videos_pexels(keyword, per_page=3)
            all_videos.extend(videos)
            time.sleep(0.5)
        
        # Download images
        print(f"📥 Downloading {min(num_images, len(all_images))} images...")
        downloaded_images = []
        
        # Shuffle and select unique images
        random.shuffle(all_images)
        seen_ids = set()
        
        for img in all_images:
            if len(downloaded_images) >= num_images:
                break
            
            if img['id'] in seen_ids:
                continue
            seen_ids.add(img['id'])
            
            filename = f"images/img_{img['id']}.jpg"
            filepath = self.download_file(img['url'], filename)
            
            if filepath:
                downloaded_images.append(filepath)
                print(f"   ✓ {filename} ({img['source']})")
        
        # Download videos
        print(f"📥 Downloading {min(num_videos, len(all_videos))} videos...")
        downloaded_videos = []
        
        # Shuffle and select unique videos
        random.shuffle(all_videos)
        seen_ids = set()
        
        for vid in all_videos:
            if len(downloaded_videos) >= num_videos:
                break
            
            if vid['id'] in seen_ids:
                continue
            seen_ids.add(vid['id'])
            
            filename = f"videos/vid_{vid['id']}.mp4"
            filepath = self.download_file(vid['url'], filename)
            
            if filepath:
                downloaded_videos.append(filepath)
                print(f"   ✓ {filename} (duration: {vid['duration']}s)")
        
        # If we couldn't get enough media, try generic search
        if len(downloaded_images) < num_images:
            print("⚠️  Not enough images found, trying generic search...")
            generic_images = self.search_images_pexels("technology abstract", per_page=10)
            
            for img in generic_images:
                if len(downloaded_images) >= num_images:
                    break
                if img['id'] not in seen_ids:
                    filename = f"images/img_{img['id']}.jpg"
                    filepath = self.download_file(img['url'], filename)
                    if filepath:
                        downloaded_images.append(filepath)
        
        print(f"✅ Downloaded {len(downloaded_images)} images and {len(downloaded_videos)} videos")
        
        return {
            'images': downloaded_images,
            'videos': downloaded_videos
        }
    
    def clean_media_folder(self):
        """Clean up downloaded media files"""
        import shutil
        
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
            os.makedirs(f"{self.output_dir}/images", exist_ok=True)
            os.makedirs(f"{self.output_dir}/videos", exist_ok=True)
            print("🧹 Media folder cleaned")


def main():
    """Test the media fetcher"""
    fetcher = MediaFetcher()
    
    # Test with sample keywords
    keywords = "artificial intelligence, technology, innovation"
    
    media = fetcher.fetch_media_for_script(
        keywords=keywords,
        num_images=3,
        num_videos=2
    )
    
    print(f"\n📊 Results:")
    print(f"Images: {len(media['images'])}")
    for img in media['images']:
        print(f"  - {img}")
    
    print(f"\nVideos: {len(media['videos'])}")
    for vid in media['videos']:
        print(f"  - {vid}")


if __name__ == "__main__":
    main()
