# Reddit Cleanup Scripts

OAuth-based Python scripts to bulk delete Reddit comments and posts based on subreddit and keyword filters.

## Features

- Delete comments and posts from specific subreddits
- Delete content containing specific keywords
- OAuth authentication (no password storage needed)
- Rate-limited to respect Reddit's API limits
- Progress reporting with real-time updates

## Requirements

- Python 3.x
- PRAW (Python Reddit API Wrapper)

```bash
pip install praw
```

## Setup

### 1. Create a Reddit App

1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app..."
3. Select "script" type
4. Fill in:
   - **name:** Any name (e.g., "cleanup-script")
   - **redirect uri:** `http://localhost:8080`
5. Click "create app"
6. Note your **client ID** (string under the app name) and **secret**

### 2. Configure Scripts

Edit both scripts and update these lines:

```python
REDDIT_CLIENT_ID = "your_client_id_here"
REDDIT_CLIENT_SECRET = "your_secret_here"
```

### 3. Customize Deletion Criteria

Edit the `DELETE_SUBREDDITS` set and `DELETE_KEYWORDS` list in each script to match what you want to delete.

**Example subreddits:**
```python
DELETE_SUBREDDITS = {
    'example_subreddit1',
    'example_subreddit2',
}
```

**Example keywords:**
```python
DELETE_KEYWORDS = [
    'keyword1',
    'keyword2',
]
```

## Usage

### Delete Comments

```bash
python3 reddit-cleanup-oauth.py
```

### Delete Posts

```bash
python3 reddit-cleanup-posts.py
```

### Authorization Flow

1. Script opens a browser window
2. Log in to Reddit (if not already logged in)
3. Click "Allow" to authorize the app
4. Script automatically fetches and deletes matching content

## How It Works

1. **OAuth Authentication**: Uses Reddit's OAuth flow for secure authentication
2. **Fetch Content**: Retrieves all your comments/posts
3. **Filter**: Checks each item against subreddit and keyword filters
4. **Preview**: Shows sample of items to be deleted
5. **Delete**: Removes items with 2-second delay between deletions (API rate limiting)

## Safety Features

- **Preview before deletion**: Shows what will be deleted
- **Rate limiting**: 2-second delay between deletions
- **100% success tracking**: Reports any errors
- **Case-insensitive matching**: Keywords match regardless of capitalization

## Output Example

```
Total comments: 1874
Comments to delete: 474

SAMPLE OF COMMENTS TO BE DELETED (showing first 10):

1. r/example_subreddit
   Reason: subreddit: r/example_subreddit
   Preview: This is a preview of the comment text...

...

Deleting comments...
[1/474] Deleted from r/example_subreddit
[2/474] Deleted from r/another_subreddit
...

================================================================================
Deletion complete! Deleted 474 out of 474 comments.
================================================================================
```

## Important Notes

- **Irreversible**: Deleted comments and posts cannot be recovered
- **API Limits**: Scripts respect Reddit's rate limits (2 seconds between deletions)
- **Reusable**: Save your refresh token for future use (printed after first auth)
- **Privacy**: Credentials stay local - never shared with third parties

## License

MIT

## Disclaimer

Use at your own risk. Always review what will be deleted before proceeding. The authors are not responsible for any unintended deletions.
