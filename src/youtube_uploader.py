"""
YouTube Uploader - Uploads videos to YouTube using YouTube Data API v3
Requires OAuth2 authentication
"""

import os
import pickle
from typing import Optional, Dict
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
import yaml


class YouTubeUploader:
    """Upload videos to YouTube with metadata"""
    
    # OAuth2 scopes
    SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
    
    def __init__(self, config: dict, credentials_dir: str = "credentials"):
        self.config = config
        self.credentials_dir = credentials_dir
        os.makedirs(credentials_dir, exist_ok=True)
        
        self.client_secrets_file = os.getenv(
            'YOUTUBE_CLIENT_SECRETS_FILE',
            'client_secrets.json'
        )
        self.token_file = os.path.join(credentials_dir, 'token.pickle')
        
        self.youtube = None
        
        print("📺 YouTube Uploader initialized")
    
    def authenticate(self) -> bool:
        """
        Authenticate with YouTube API
        
        Returns:
            True if authentication successful
        """
        creds = None
        
        # Check for saved token
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, let user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("🔄 Refreshing access token...")
                creds.refresh(Request())
            else:
                if not os.path.exists(self.client_secrets_file):
                    print("❌ client_secrets.json not found!")
                    print("   Download it from Google Cloud Console:")
                    print("   https://console.cloud.google.com/apis/credentials")
                    return False
                
                print("🔐 Starting OAuth2 authentication flow...")
                print("   A browser window will open for authorization")
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.client_secrets_file,
                    self.SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
            
            print("✅ Credentials saved")
        
        # Build YouTube API client
        try:
            self.youtube = build('youtube', 'v3', credentials=creds)
            print("✅ YouTube API authenticated")
            return True
        except Exception as e:
            print(f"❌ Error building YouTube client: {e}")
            return False
    
    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list = None,
        category: str = "28",  # Science & Technology
        privacy_status: str = "private"
    ) -> Optional[str]:
        """
        Upload video to YouTube
        
        Args:
            video_path: Path to video file
            title: Video title (max 100 chars)
            description: Video description (max 5000 chars)
            tags: List of tags (max 500 chars total)
            category: YouTube category ID
            privacy_status: 'public', 'private', or 'unlisted'
            
        Returns:
            Video ID if successful, None otherwise
        """
        if not self.youtube:
            print("❌ Not authenticated. Call authenticate() first.")
            return None
        
        if not os.path.exists(video_path):
            print(f"❌ Video file not found: {video_path}")
            return None
        
        try:
            print(f"📤 Uploading video to YouTube...")
            print(f"   Title: {title}")
            print(f"   Privacy: {privacy_status}")
            
            # Prepare video metadata
            body = {
                'snippet': {
                    'title': title[:100],  # Max 100 chars
                    'description': description[:5000],  # Max 5000 chars
                    'tags': tags or [],
                    'categoryId': category
                },
                'status': {
                    'privacyStatus': privacy_status,
                    'selfDeclaredMadeForKids': False
                }
            }
            
            # Create media upload
            media = MediaFileUpload(
                video_path,
                mimetype='video/*',
                resumable=True,
                chunksize=1024 * 1024  # 1 MB chunks
            )
            
            # Execute upload
            request = self.youtube.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = None
            print("   Uploading...")
            
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    print(f"   Upload progress: {progress}%")
            
            video_id = response['id']
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            print(f"✅ Video uploaded successfully!")
            print(f"   Video ID: {video_id}")
            print(f"   URL: {video_url}")
            
            return video_id
            
        except HttpError as e:
            print(f"❌ HTTP Error: {e.resp.status} - {e.content}")
            return None
        except Exception as e:
            print(f"❌ Error uploading video: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def upload_with_config(
        self,
        video_path: str,
        script_data: Dict
    ) -> Optional[str]:
        """
        Upload video using configuration templates
        
        Args:
            video_path: Path to video file
            script_data: Dict with 'title', 'script', 'keywords'
            
        Returns:
            Video ID if successful
        """
        youtube_config = self.config['youtube']
        
        # Format title
        title = youtube_config['title_template'].format(
            topic=script_data.get('title', 'Latest News')
        )
        
        # Format description
        script = script_data.get('script', '')
        script_summary = script[:200] + "..." if len(script) > 200 else script
        
        description = youtube_config['description_template'].format(
            script_summary=script_summary
        )
        
        # Prepare tags
        keywords = script_data.get('keywords', '')
        custom_tags = [k.strip() for k in keywords.split(',') if k.strip()]
        all_tags = custom_tags + youtube_config['tags']
        
        # Upload
        return self.upload_video(
            video_path=video_path,
            title=title,
            description=description,
            tags=all_tags[:15],  # YouTube allows max 15 tags
            category=str(youtube_config['category']),
            privacy_status=youtube_config['privacy_status']
        )
    
    def get_upload_limits(self) -> Optional[Dict]:
        """Get channel's upload limits"""
        if not self.youtube:
            return None
        
        try:
            # Get channel info
            request = self.youtube.channels().list(
                part='contentDetails,statistics',
                mine=True
            )
            response = request.execute()
            
            if response['items']:
                channel = response['items'][0]
                return {
                    'channel_id': channel['id'],
                    'video_count': channel['statistics'].get('videoCount', 0),
                    'subscriber_count': channel['statistics'].get('subscriberCount', 0),
                    'view_count': channel['statistics'].get('viewCount', 0)
                }
            
            return None
            
        except Exception as e:
            print(f"❌ Error getting channel info: {e}")
            return None


def main():
    """Test YouTube uploader"""
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    uploader = YouTubeUploader(config)
    
    print("\n" + "="*60)
    print("YouTube Uploader - Setup Instructions")
    print("="*60)
    
    print("\n1. Create a Google Cloud Project:")
    print("   https://console.cloud.google.com/")
    
    print("\n2. Enable YouTube Data API v3:")
    print("   https://console.cloud.google.com/apis/library/youtube.googleapis.com")
    
    print("\n3. Create OAuth 2.0 credentials:")
    print("   - Go to APIs & Services > Credentials")
    print("   - Create OAuth client ID (Desktop app)")
    print("   - Download JSON and save as 'client_secrets.json'")
    
    print("\n4. Configure OAuth consent screen:")
    print("   - Add test users (your email)")
    print("   - Add scope: https://www.googleapis.com/auth/youtube.upload")
    
    print("\n5. Run authentication:")
    print("   python src/youtube_uploader.py")
    
    print("\n" + "="*60)
    
    # Try to authenticate
    if os.path.exists(uploader.client_secrets_file):
        print("\n🔐 Found client_secrets.json, attempting authentication...")
        if uploader.authenticate():
            limits = uploader.get_upload_limits()
            if limits:
                print(f"\n📊 Channel Stats:")
                print(f"   Videos: {limits['video_count']}")
                print(f"   Subscribers: {limits['subscriber_count']}")
                print(f"   Views: {limits['view_count']}")
    else:
        print(f"\n⚠️  client_secrets.json not found in current directory")
        print("   Follow the setup instructions above")


if __name__ == "__main__":
    main()
