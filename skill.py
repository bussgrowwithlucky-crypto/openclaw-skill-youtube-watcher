#!/usr/bin/env python3
"""
youtube-watcher - Automated YouTube browsing, scrolling, and video analysis
Zero API cost - uses browser automation
"""
import sys
import json
import time
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

CONFIG_FILE = Path(__file__).parent / "config.json"
COOKIES_FILE = Path(__file__).parent / "youtube_cookies.json"

def load_cookies():
    """Load YouTube cookies if available"""
    if COOKIES_FILE.exists():
        with open(COOKIES_FILE) as f:
            return json.load(f)
    return None

def save_cookies(cookies):
    """Save YouTube cookies"""
    with open(COOKIES_FILE, 'w') as f:
        json.dump(cookies, f, indent=2)

def browse_youtube(query=None, scroll_count=3, headless=True):
    """Browse YouTube, scroll, and extract video data"""
    if not HAS_PLAYWRIGHT:
        return {"error": "pip install playwright"}
    
    results = {
        "query": query or "trending",
        "videos": [],
        "scrolls": scroll_count
    }
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            
            # Load cookies if available
            cookies = load_cookies()
            if cookies:
                context.add_cookies(cookies)
            
            page = context.new_page()
            
            # Navigate to YouTube
            if query:
                url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            else:
                url = "https://www.youtube.com/feed/trending"
            
            print(f"🎥 Navigating to: {url}")
            page.goto(url, wait_until="networkidle")
            time.sleep(2)
            
            # Scroll and collect videos
            for i in range(scroll_count):
                print(f"  Scrolling ({i+1}/{scroll_count})...")
                page.evaluate("window.scrollBy(0, 800)")
                time.sleep(1.5)
            
            # Extract video data
            videos = page.query_selector_all("ytd-video-renderer, ytd-rich-item-renderer")
            print(f"  Found {len(videos)} video elements")
            
            for video in videos[:20]:  # Limit to 20 videos
                try:
                    # Title
                    title_elem = video.query_selector("#video-title, .ytd-rich-grid-media #video-title")
                    title = title_elem.get_attribute("title") or title_elem.inner_text() if title_elem else "Unknown"
                    
                    # Channel
                    channel_elem = video.query_selector("#channel-name a, #channel-info a")
                    channel = channel_elem.inner_text() if channel_elem else "Unknown"
                    
                    # Views
                    views_elem = video.query_selector("#metadata-line span")
                    views = views_elem.inner_text() if views_elem else "Unknown"
                    
                    # URL
                    link_elem = video.query_selector("a#video-title-link, a#video-title")
                    href = link_elem.get_attribute("href") if link_elem else ""
                    video_id = href.split("v=")[-1].split("&")[0] if "v=" in href else ""
                    
                    results["videos"].append({
                        "title": title[:100],
                        "channel": channel[:50],
                        "views": views,
                        "video_id": video_id,
                        "url": f"https://youtube.com{href}" if href.startswith("/") else href
                    })
                except Exception as e:
                    continue
            
            # Save cookies for next time
            save_cookies(context.cookies())
            
            browser.close()
            
    except Exception as e:
        return {"error": str(e)}
    
    return results

def get_video_info(video_id):
    """Get detailed info about a specific video"""
    if not HAS_PLAYWRIGHT:
        return {"error": "pip install playwright"}
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            
            cookies = load_cookies()
            if cookies:
                context.add_cookies(cookies)
            
            page = context.new_page()
            url = f"https://www.youtube.com/watch?v={video_id}"
            page.goto(url, wait_until="networkidle")
            time.sleep(2)
            
            # Extract video info
            title = page.query_selector("h1 .ytd-video-primary-info-renderer")
            description = page.query_selector("#description-inline-expander")
            views = page.query_selector(".ytd-video-view-count-renderer")
            
            info = {
                "video_id": video_id,
                "title": title.inner_text() if title else "Unknown",
                "description": description.inner_text()[:500] if description else "",
                "views": views.inner_text() if views else "Unknown",
                "url": url
            }
            
            browser.close()
            return info
            
    except Exception as e:
        return {"error": str(e)}

def main():
    if not HAS_PLAYWRIGHT:
        print("❌ pip install playwright")
        print("   Then: playwright install chromium")
        sys.exit(1)
    
    if len(sys.argv) < 2:
        print("🎥 YouTube Watcher")
        print("")
        print("Usage:")
        print(f"  {sys.argv[0]} browse [query] [scroll_count]")
        print(f"  {sys.argv[0]} info <video_id>")
        print("")
        print("Examples:")
        print(f'  {sys.argv[0]} browse "AI tools" 5')
        print(f'  {sys.argv[0]} info dQw4w9WgXcQ')
        print(f'  {sys.argv[0]} browse  # Trending page')
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "browse":
        query = sys.argv[2] if len(sys.argv) > 2 else None
        scroll_count = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        
        print(f"🎥 Browsing YouTube: {query or 'Trending'}")
        print(f"   Will scroll {scroll_count} times...")
        print("")
        
        results = browse_youtube(query, scroll_count)
        
        if "error" in results:
            print(f"❌ {results['error']}")
            sys.exit(1)
        
        print(f"✅ Found {len(results['videos'])} videos")
        print("")
        
        for i, video in enumerate(results['videos'][:10], 1):
            print(f"{i}. {video['title']}")
            print(f"   Channel: {video['channel']}")
            print(f"   Views: {video['views']}")
            print(f"   URL: {video['url']}")
            print("")
    
    elif command == "info":
        if len(sys.argv) < 3:
            print("❌ Missing video ID")
            sys.exit(1)
        
        video_id = sys.argv[2]
        info = get_video_info(video_id)
        
        if "error" in info:
            print(f"❌ {info['error']}")
            sys.exit(1)
        
        print(json.dumps(info, indent=2, ensure_ascii=False))
    
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()
