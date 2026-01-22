"""
News Fetcher with RAG (Retrieval Augmented Generation)
Fetches news from multiple free sources and implements vector search
"""

import os
import requests
import feedparser
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import pickle
from dotenv import load_dotenv
import yaml

load_dotenv()


class NewsRAG:
    """RAG system for news articles using FAISS and sentence transformers"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.embedding_model = SentenceTransformer(
            config['rag']['embedding_model']
        )
        self.articles = []
        self.embeddings = None
        self.index = None
        
    def fetch_newsapi(self) -> List[Dict]:
        """Fetch news from NewsAPI (free tier: 100 requests/day)"""
        api_key = os.getenv('NEWSAPI_KEY')
        if not api_key:
            print("⚠️  NewsAPI key not found, skipping...")
            return []
        
        articles = []
        base_url = "https://newsapi.org/v2/top-headlines"
        
        for category in self.config['news']['categories']:
            params = {
                'apiKey': api_key,
                'category': category,
                'language': self.config['news']['language'],
                'country': self.config['news']['country'],
                'pageSize': self.config['news']['max_articles']
            }
            
            try:
                response = requests.get(base_url, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                
                for article in data.get('articles', []):
                    articles.append({
                        'title': article.get('title', ''),
                        'description': article.get('description', ''),
                        'content': article.get('content', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', {}).get('name', ''),
                        'published_at': article.get('publishedAt', ''),
                        'category': category
                    })
            except Exception as e:
                print(f"❌ Error fetching from NewsAPI ({category}): {e}")
        
        return articles
    
    def fetch_rss_feeds(self) -> List[Dict]:
        """Fetch news from free RSS feeds as backup"""
        feeds = [
            'http://feeds.bbci.co.uk/news/technology/rss.xml',
            'http://feeds.bbci.co.uk/news/science_and_environment/rss.xml',
            'https://www.wired.com/feed/rss',
            'https://techcrunch.com/feed/',
        ]
        
        articles = []
        for feed_url in feeds:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:5]:  # Top 5 from each feed
                    articles.append({
                        'title': entry.get('title', ''),
                        'description': entry.get('summary', ''),
                        'content': entry.get('description', ''),
                        'url': entry.get('link', ''),
                        'source': feed.feed.get('title', 'RSS Feed'),
                        'published_at': entry.get('published', ''),
                        'category': 'general'
                    })
            except Exception as e:
                print(f"⚠️  Error fetching RSS feed {feed_url}: {e}")
        
        return articles
    
    def fetch_all_news(self) -> List[Dict]:
        """Fetch news from all available sources"""
        print("📰 Fetching news from multiple sources...")
        
        # Try NewsAPI first
        articles = self.fetch_newsapi()
        
        # If NewsAPI fails or returns few articles, use RSS feeds
        if len(articles) < 5:
            print("📡 Fetching from RSS feeds as backup...")
            rss_articles = self.fetch_rss_feeds()
            articles.extend(rss_articles)
        
        # Remove duplicates based on title
        seen_titles = set()
        unique_articles = []
        for article in articles:
            if article['title'] and article['title'] not in seen_titles:
                seen_titles.add(article['title'])
                unique_articles.append(article)
        
        print(f"✅ Fetched {len(unique_articles)} unique articles")
        self.articles = unique_articles
        return unique_articles
    
    def build_index(self):
        """Build FAISS index for vector similarity search"""
        if not self.articles:
            raise ValueError("No articles to index. Fetch news first.")
        
        print("🔨 Building vector index...")
        
        # Create embeddings for each article
        texts = [
            f"{a['title']} {a['description']} {a['content']}"
            for a in self.articles
        ]
        
        self.embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        # Build FAISS index
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(self.embeddings)
        
        print(f"✅ Index built with {len(self.articles)} articles")
    
    def search(self, query: str, top_k: Optional[int] = None) -> List[Dict]:
        """Search for relevant articles using semantic similarity"""
        if self.index is None:
            raise ValueError("Index not built. Call build_index() first.")
        
        if top_k is None:
            top_k = self.config['rag']['top_k']
        
        # Encode query
        query_embedding = self.embedding_model.encode([query], convert_to_numpy=True)
        
        # Search
        distances, indices = self.index.search(query_embedding, top_k)
        
        # Return results
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.articles):
                article = self.articles[idx].copy()
                article['relevance_score'] = float(1 / (1 + distance))  # Convert distance to similarity
                results.append(article)
        
        return results
    
    def get_trending_topics(self) -> List[str]:
        """Extract trending topics from fetched articles"""
        if not self.articles:
            return []
        
        # Simple keyword extraction from titles
        from collections import Counter
        import re
        
        words = []
        for article in self.articles:
            title = article['title'].lower()
            # Extract words (simple approach)
            article_words = re.findall(r'\b\w{4,}\b', title)
            words.extend(article_words)
        
        # Get most common words (excluding common stop words)
        stop_words = {'that', 'this', 'with', 'from', 'have', 'been', 'will', 'their'}
        filtered_words = [w for w in words if w not in stop_words]
        
        common_words = Counter(filtered_words).most_common(10)
        return [word for word, count in common_words if count > 1]
    
    def save_index(self, filepath: str = "data/news_index.pkl"):
        """Save the index and articles for later use"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data = {
            'articles': self.articles,
            'embeddings': self.embeddings,
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
        
        # Save FAISS index separately
        if self.index:
            faiss.write_index(self.index, filepath.replace('.pkl', '.faiss'))
        
        print(f"💾 Index saved to {filepath}")
    
    def load_index(self, filepath: str = "data/news_index.pkl"):
        """Load previously saved index"""
        if not os.path.exists(filepath):
            return False
        
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        self.articles = data['articles']
        self.embeddings = data['embeddings']
        
        # Load FAISS index
        faiss_path = filepath.replace('.pkl', '.faiss')
        if os.path.exists(faiss_path):
            self.index = faiss.read_index(faiss_path)
        
        print(f"📂 Index loaded from {filepath}")
        return True


def main():
    """Test the news fetcher"""
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    rag = NewsRAG(config)
    
    # Fetch news
    articles = rag.fetch_all_news()
    
    if articles:
        print(f"\n📊 Sample articles:")
        for i, article in enumerate(articles[:3], 1):
            print(f"\n{i}. {article['title']}")
            print(f"   Source: {article['source']}")
            print(f"   Category: {article['category']}")
        
        # Build index
        rag.build_index()
        
        # Test search
        print("\n🔍 Testing search for 'artificial intelligence':")
        results = rag.search("artificial intelligence", top_k=3)
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result['title']} (score: {result['relevance_score']:.3f})")
        
        # Get trending topics
        print("\n📈 Trending topics:")
        topics = rag.get_trending_topics()
        print(", ".join(topics[:5]))
        
        # Save index
        rag.save_index()


if __name__ == "__main__":
    main()
