"""
LMStudio Client - Interface for local LLM via OpenAI-compatible API
Generates YouTube scripts based on news articles
"""

import os
from typing import List, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv
import yaml

load_dotenv()


class LMStudioClient:
    """Client for interacting with LMStudio's local LLM"""
    
    def __init__(self, config: Dict):
        self.config = config
        
        # Initialize OpenAI client pointing to LMStudio
        api_base = os.getenv('LMSTUDIO_API_BASE', 'http://localhost:1234/v1')
        
        self.client = OpenAI(
            base_url=api_base,
            api_key="lm-studio"  # LMStudio doesn't require real API key
        )
        
        self.model = os.getenv('LMSTUDIO_MODEL', 'local-model')
        self.system_prompt = config['llm']['system_prompt']
        
        print(f"🤖 LMStudio client initialized: {api_base}")
    
    def test_connection(self) -> bool:
        """Test if LMStudio is running and responding"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10,
                temperature=0.7
            )
            print("✅ LMStudio connection successful")
            return True
        except Exception as e:
            print(f"❌ LMStudio connection failed: {e}")
            print("   Make sure LMStudio is running with a model loaded!")
            return False
    
    def generate_script(
        self,
        articles: List[Dict],
        topic: Optional[str] = None,
        target_duration: int = 90
    ) -> Dict[str, str]:
        """
        Generate a YouTube video script from news articles
        
        Args:
            articles: List of news articles with title, description, content
            topic: Optional specific topic/angle for the video
            target_duration: Target video duration in seconds
            
        Returns:
            Dict with 'title', 'script', 'keywords', 'hook'
        """
        # Prepare context from articles
        context = self._prepare_context(articles)
        
        # Calculate word count (average speaking rate: 130-150 words/minute)
        target_words = int(target_duration / 60 * 140)
        
        # Build prompt
        if topic:
            topic_instruction = f"\nFocus the video on this specific angle: {topic}"
        else:
            topic_instruction = ""
        
        prompt = f"""Based on these recent news articles, create an engaging YouTube video script:

{context}

{topic_instruction}

Requirements:
- Target length: {target_words} words (approximately {target_duration} seconds when spoken)
- Include a catchy hook in the first 5 seconds
- Structure: Hook → Main Content (2-3 key points) → Call-to-action
- Use engaging, conversational language
- Add emotional elements to keep viewers interested
- End with a question or call-to-action for engagement

Format your response as:
TITLE: [catchy video title]
HOOK: [attention-grabbing opening line]
KEYWORDS: [5-7 keywords for media search, comma-separated]

SCRIPT:
[Full script with clear paragraphs]
"""
        
        try:
            print("✍️  Generating script with LMStudio...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.config['llm']['temperature'],
                max_tokens=self.config['llm']['max_tokens']
            )
            
            content = response.choices[0].message.content
            
            # Parse the response
            parsed = self._parse_script_response(content)
            
            print(f"✅ Script generated: {len(parsed['script'].split())} words")
            print(f"   Title: {parsed['title'][:50]}...")
            
            return parsed
            
        except Exception as e:
            print(f"❌ Error generating script: {e}")
            # Return fallback script
            return self._fallback_script(articles)
    
    def _prepare_context(self, articles: List[Dict], max_articles: int = 5) -> str:
        """Prepare article context for the prompt"""
        context_parts = []
        
        for i, article in enumerate(articles[:max_articles], 1):
            title = article.get('title', 'No title')
            description = article.get('description', '')
            content = article.get('content', '')[:300]  # Limit content length
            
            context_parts.append(
                f"Article {i}: {title}\n"
                f"{description}\n"
                f"{content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _parse_script_response(self, response: str) -> Dict[str, str]:
        """Parse the LLM response into structured format"""
        lines = response.split('\n')
        
        result = {
            'title': '',
            'hook': '',
            'keywords': '',
            'script': ''
        }
        
        current_section = None
        script_lines = []
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('TITLE:'):
                result['title'] = line.replace('TITLE:', '').strip()
            elif line.startswith('HOOK:'):
                result['hook'] = line.replace('HOOK:', '').strip()
            elif line.startswith('KEYWORDS:'):
                result['keywords'] = line.replace('KEYWORDS:', '').strip()
            elif line.startswith('SCRIPT:'):
                current_section = 'script'
            elif current_section == 'script' and line:
                script_lines.append(line)
        
        result['script'] = '\n\n'.join(script_lines)
        
        # Fallbacks
        if not result['title']:
            result['title'] = "Breaking News: Latest Technology Trends"
        if not result['keywords']:
            result['keywords'] = "technology, news, innovation, trends, breaking"
        if not result['hook']:
            result['hook'] = result['script'][:100] if result['script'] else "Today's most important news..."
        
        return result
    
    def _fallback_script(self, articles: List[Dict]) -> Dict[str, str]:
        """Generate a simple fallback script if LLM fails"""
        if not articles:
            return {
                'title': "Technology News Update",
                'hook': "Here are today's top technology stories",
                'keywords': "technology, news, updates, innovation",
                'script': "Stay tuned for the latest technology news and updates."
            }
        
        # Simple script from first article
        article = articles[0]
        script = f"""
{article.get('title', 'Breaking News')}

{article.get('description', '')}

This is just one of many fascinating developments in technology today. 
Make sure to stay updated with the latest trends and innovations.

What are your thoughts on this? Let us know in the comments below!
Don't forget to like and subscribe for more tech news and insights.
"""
        
        return {
            'title': article.get('title', 'Technology News Update'),
            'hook': article.get('title', 'Today\'s top story'),
            'keywords': f"{article.get('category', 'technology')}, news, breaking, trending, update",
            'script': script.strip()
        }
    
    def generate_summary(self, script: str, max_length: int = 200) -> str:
        """Generate a short summary for YouTube description"""
        try:
            prompt = f"Summarize this video script in {max_length} characters or less:\n\n{script}"
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that creates concise summaries."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=100
            )
            
            return response.choices[0].message.content.strip()
        except:
            # Fallback: use first 200 chars of script
            return script[:max_length] + "..."


def main():
    """Test the LMStudio client"""
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    client = LMStudioClient(config)
    
    # Test connection
    if not client.test_connection():
        print("\n⚠️  Please start LMStudio and load a model first!")
        return
    
    # Test script generation with sample articles
    sample_articles = [
        {
            'title': 'New AI Model Breaks Performance Records',
            'description': 'Researchers announce breakthrough in artificial intelligence capabilities.',
            'content': 'A team of researchers has developed a new AI model that surpasses previous benchmarks...',
            'category': 'technology'
        },
        {
            'title': 'Quantum Computing Reaches New Milestone',
            'description': 'Scientists achieve quantum supremacy in latest experiment.',
            'content': 'The breakthrough could revolutionize computing and cryptography...',
            'category': 'science'
        }
    ]
    
    print("\n📝 Generating sample script...")
    result = client.generate_script(sample_articles, target_duration=60)
    
    print(f"\n{'='*60}")
    print(f"TITLE: {result['title']}")
    print(f"{'='*60}")
    print(f"\nKEYWORDS: {result['keywords']}")
    print(f"\nHOOK: {result['hook']}")
    print(f"\nSCRIPT:\n{result['script']}")
    print(f"\n{'='*60}")


if __name__ == "__main__":
    main()
