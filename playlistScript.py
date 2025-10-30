import os
import re
from difflib import SequenceMatcher
from googleapiclient.discovery import build

def universal_clean_title(title):
    """Clean titles for better matching - works with any playlist"""
    # Remove common video tags and descriptors
    tags_to_remove = [
        r'\[[^\]]*\]', r'\([^\)]*\)',  # Remove anything in brackets/parentheses
        r'1080p', r'720p', r'480p', r'HD', r'FULL HD', r'4K', r'60FPS',
        r'official', r'official video', r'official audio',
        r'video', r'audio', r'lyrics', r'lyric video',
        r'MP3', r'MP4', r'M4A', r'WEBRip', r'x264',
        r'download', r'free download', r'stream',
        r'\(?ft\.?[^\)]*\)?', r'\(?feat\.?[^\)]*\)?',  # Featured artists
    ]
    
    cleaned = title.lower()
    for tag in tags_to_remove:
        cleaned = re.sub(tag, '', cleaned, flags=re.IGNORECASE)
    
    # Remove extra spaces and punctuation
    cleaned = re.sub(r'[^\w\s]', ' ', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return cleaned

def extract_possible_numbers(text):
    """Extract any numbers that might be lesson/episode numbers"""
    # Patterns for common numbering: 1.3, 1-3, #1, Episode 1, Part 1, etc.
    patterns = [
        r'\b(\d+\.\d+)\b',           # 1.3, 2.1, etc.
        r'\b(\d+)\s*-\s*\d+',        # 1-3, 15-20 (take first number)
        r'#\s*(\d+)',                # #1, #15
        r'episode\s*(\d+)',          # episode 1
        r'part\s*(\d+)',             # part 1
        r'\b(\d+)\s*:\s*',           # 1: Title
        r'^(\d+)\.\s+',              # 1. Title
        r'\b(\d+)\b',                # any standalone number
    ]
    
    numbers = []
    for pattern in patterns:
        matches = re.findall(pattern, text.lower())
        numbers.extend(matches)
    
    return numbers

def calculate_similarity_score(playlist_title, filename):
    """Calculate how similar playlist title and filename are"""
    clean_playlist = universal_clean_title(playlist_title)
    clean_filename = universal_clean_title(filename)
    
    # Strategy 1: Direct string similarity
    similarity = SequenceMatcher(None, clean_playlist, clean_filename).ratio()
    
    # Strategy 2: Word overlap
    playlist_words = set(clean_playlist.split())
    filename_words = set(clean_filename.split())
    
    if playlist_words and filename_words:
        common_words = playlist_words.intersection(filename_words)
        word_overlap = len(common_words) / len(playlist_words.union(filename_words))
    else:
        word_overlap = 0
    
    # Strategy 3: Number matching
    playlist_numbers = extract_possible_numbers(playlist_title)
    filename_numbers = extract_possible_numbers(filename)
    number_match = 1.0 if (playlist_numbers and filename_numbers and 
                          any(pn in filename_numbers for pn in playlist_numbers)) else 0
    
    # Strategy 4: Substring matching
    substring_match = 1 if (clean_playlist in clean_filename or 
                           clean_filename in clean_playlist) else 0
    
    # Combined score (weighted)
    combined_score = (
        similarity * 0.4 +
        word_overlap * 0.3 +
        number_match * 0.2 +
        substring_match * 0.1
    )
    
    return combined_score, {
        'similarity': similarity,
        'word_overlap': word_overlap,
        'number_match': number_match,
        'substring_match': substring_match
    }

def universal_playlist_renamer(folder_path, playlist_videos):
    """Universal renamer that works with any playlist"""
    print("🌍 UNIVERSAL PLAYLIST RENAMER")
    print("This works with any playlist, not just specific patterns")
    
    files = os.listdir(folder_path)
    print(f"📁 Found {len(files)} local files")
    print(f"🎬 Processing {len(playlist_videos)} playlist videos")
    
    renamed_count = 0
    used_files = set()
    
    # First pass: Try to find high-confidence matches
    print("\n🔍 First pass: High-confidence matching...")
    high_confidence_matches = []
    
    for index, playlist_title in enumerate(playlist_videos, start=1):
        best_match = None
        best_score = 0
        best_details = {}
        
        for filename in files:
            if filename in used_files:
                continue
                
            score, details = calculate_similarity_score(playlist_title, filename)
            
            if score > best_score and score > 0.7:  # High confidence threshold
                best_score = score
                best_match = filename
                best_details = details
        
        if best_match:
            high_confidence_matches.append((index, playlist_title, best_match, best_score, best_details))
            used_files.add(best_match)
    
    # Second pass: Lower confidence matches
    print("🔍 Second pass: Lower-confidence matching...")
    low_confidence_matches = []
    
    for index, playlist_title in enumerate(playlist_videos, start=1):
        # Skip if already matched in first pass
        if any(match[0] == index for match in high_confidence_matches):
            continue
            
        best_match = None
        best_score = 0
        best_details = {}
        
        for filename in files:
            if filename in used_files:
                continue
                
            score, details = calculate_similarity_score(playlist_title, filename)
            
            if score > best_score and score > 0.4:  # Lower confidence threshold
                best_score = score
                best_match = filename
                best_details = details
        
        if best_match:
            low_confidence_matches.append((index, playlist_title, best_match, best_score, best_details))
            used_files.add(best_match)
    
    # Rename high confidence matches
    print("\n✅ High confidence matches:")
    for index, playlist_title, filename, score, details in high_confidence_matches:
        old_path = os.path.join(folder_path, filename)
        name, ext = os.path.splitext(filename)
        
        clean_title = re.sub(r'[<>:"/\\|?*]', '', playlist_title)
        clean_title = re.sub(r'\s+', ' ', clean_title).strip()
        
        new_filename = f"{index:03d} - {clean_title}{ext}"
        new_path = os.path.join(folder_path, new_filename)
        
        try:
            os.rename(old_path, new_path)
            renamed_count += 1
            print(f"  [{index:03d}] '{filename}' -> '{new_filename}' (score: {score:.2f})")
        except Exception as e:
            print(f"  ❌ Error renaming {filename}: {e}")
    
    # Ask about low confidence matches
    if low_confidence_matches:
        print(f"\n⚠️  {len(low_confidence_matches)} low confidence matches found:")
        for index, playlist_title, filename, score, details in low_confidence_matches:
            print(f"  [{index:03d}] '{filename}' -> '{playlist_title}' (score: {score:.2f})")
        
        response = input("\nRename low confidence matches? (y/n): ").strip().lower()
        if response == 'y':
            for index, playlist_title, filename, score, details in low_confidence_matches:
                old_path = os.path.join(folder_path, filename)
                name, ext = os.path.splitext(filename)
                
                clean_title = re.sub(r'[<>:"/\\|?*]', '', playlist_title)
                clean_title = re.sub(r'\s+', ' ', clean_title).strip()
                
                new_filename = f"{index:03d} - {clean_title}{ext}"
                new_path = os.path.join(folder_path, new_filename)
                
                try:
                    os.rename(old_path, new_path)
                    renamed_count += 1
                    print(f"  ✅ [{index:03d}] '{filename}' -> '{new_filename}'")
                except Exception as e:
                    print(f"  ❌ Error renaming {filename}: {e}")
    
    # Show unmatched files
    unmatched_files = [f for f in files if f not in used_files]
    if unmatched_files:
        print(f"\n📄 {len(unmatched_files)} files not matched:")
        for f in unmatched_files:
            print(f"   - {f}")
    
    # Show unmatched playlist items
    matched_indices = [match[0] for match in high_confidence_matches + low_confidence_matches]
    unmatched_playlist = [(i+1, title) for i, title in enumerate(playlist_videos) if (i+1) not in matched_indices]
    
    if unmatched_playlist:
        print(f"\n🎬 {len(unmatched_playlist)} playlist items not matched:")
        for index, title in unmatched_playlist:
            print(f"   - #{index:03d}: {title}")
    
    print(f"\n🎉 Renaming complete: {renamed_count} files renamed")

def get_playlist_videos(api_key, playlist_url):
    """Get playlist videos"""
    youtube = build('youtube', 'v3', developerKey=api_key)
    
    if 'list=' in playlist_url:
        playlist_id = playlist_url.split('list=')[-1].split('&')[0]
    else:
        playlist_id = playlist_url
    
    videos = []
    nextPageToken = None
    
    while True:
        pl_request = youtube.playlistItems().list(
            part='snippet',
            playlistId=playlist_id,
            maxResults=50,
            pageToken=nextPageToken
        )
        pl_response = pl_request.execute()
        
        for item in pl_response['items']:
            video_title = item['snippet']['title']
            videos.append(video_title)
        
        nextPageToken = pl_response.get('nextPageToken')
        if not nextPageToken:
            break
    
    return videos

# MAIN EXECUTION
if __name__ == "__main__":
    YOUR_API_KEY = "AIzaSyC9nxrLP6f1dM_DbPYw_1WcW_Sboy2Zra0"  # Replace with your actual API key
    PLAYLIST_URL = "https://youtube.com/playlist?list=PLlxmoA0rQ-Lw6tAs2fGFuXGP13-dWdKsB&si=hYJNU0XsmXCyGoQ9"
    DOWNLOAD_FOLDER = r"c:\Users\JONAS\Desktop\calic\Flutter"  # Use raw string for Windows paths
    # For Mac/Linux: "/path/to/your/downloaded/videos"
    # === END CONFIGURATION ===
    
    print("🌍 UNIVERSAL YOUTUBE PLAYLIST RENAMER")
    print("Works with any playlist - coding tutorials, music, vlogs, etc.")
    
    playlist_videos = get_playlist_videos(YOUR_API_KEY, PLAYLIST_URL)
    print(f"Found {len(playlist_videos)} videos in playlist")
    
    # Show first few titles to give user context
    print("\nFirst 3 playlist titles:")
    for i, title in enumerate(playlist_videos[:3]):
        print(f"  {i+1}. {title}")
    
    universal_playlist_renamer(DOWNLOAD_FOLDER, playlist_videos)