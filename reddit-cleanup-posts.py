#!/usr/bin/env python3
"""
Reddit Post Cleanup Script (OAuth version)
Deletes posts from specified subreddits and topics
"""

import praw
import time
import socket
import webbrowser
import sys

# Reddit API credentials
# Get these from https://www.reddit.com/prefs/apps
REDDIT_CLIENT_ID = "YOUR_CLIENT_ID"
REDDIT_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
REDDIT_REDIRECT_URI = "http://localhost:8080"

# Subreddits to DELETE posts from
DELETE_SUBREDDITS = {
    'addiction', 'abusiverelationships', 'alanon', 'adhd',
    'bipolar', 'bipolar2', 'bipolar_irl', 'bipolarreddit', 'bipolarsos', 'bipolarr4r',
    'bpd', 'bpdlovedones', 'borderlinepersonalitydisorder', 'did', 'avpd', 'aspd',
    'benzorecovery', 'bpc_157', 'relationship_advice', 'polyamory',
    'datingoverforty', 'felons', '1337x', 'darknet', 'deepweb',
    'askpsychiatry', 'antipsychiatry', 'drugnerds', 'biohacking', 'biohackers'
}

# Topics/keywords that trigger deletion (case-insensitive)
DELETE_KEYWORDS = [
    'buprenorphine', 'lithium', 'peptides', 'mots-c', 'nitrous oxide',
    'kratom', 'rehab', 'recovery', 'divorce', 'substance',
    'cannabis', 'marijuana', 'pot', 'weed', 'alcohol', 'drinking', 'drunk'
]

def receive_connection():
    """Wait for and return a connected socket from a single request."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('localhost', 8080))
    server.listen(1)
    client = server.accept()[0]
    server.close()
    return client

def send_message(client, message):
    """Send message to client and close the connection."""
    client.send(f'HTTP/1.1 200 OK\r\n\r\n{message}'.encode('utf-8'))
    client.close()

def should_delete_post(post):
    """
    Determine if a post should be deleted based on subreddit and content
    """
    # Check subreddit
    subreddit_name = post.subreddit.display_name.lower()
    if subreddit_name in DELETE_SUBREDDITS:
        return True, f"subreddit: r/{subreddit_name}"

    # Check title for keywords
    post_title = post.title.lower()
    for keyword in DELETE_KEYWORDS:
        if keyword.lower() in post_title:
            return True, f"keyword in title: {keyword}"

    # Check selftext (text posts) for keywords
    if hasattr(post, 'selftext') and post.selftext:
        post_text = post.selftext.lower()
        for keyword in DELETE_KEYWORDS:
            if keyword.lower() in post_text:
                return True, f"keyword in text: {keyword}"

    return False, None

def main():
    print("="*80)
    print("Reddit Post Cleanup - OAuth Authentication")
    print("="*80)
    print("\nInitializing Reddit OAuth...")

    # Initialize Reddit instance with OAuth
    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        redirect_uri=REDDIT_REDIRECT_URI,
        user_agent="SubPractice:v1.0 (by /u/penzrfrenz)"
    )

    # Generate authorization URL
    scopes = ['identity', 'edit', 'history', 'read']
    state = str(time.time())
    auth_url = reddit.auth.url(scopes, state, 'permanent')

    print("\n" + "="*80)
    print("AUTHORIZATION REQUIRED")
    print("="*80)
    print("\nA browser window will open. Please:")
    print("1. Log in to Reddit if needed")
    print("2. Click 'Allow' to authorize the app")
    print("3. Wait for the confirmation message")
    print("\nOpening browser in 3 seconds...")
    time.sleep(3)

    # Open browser
    webbrowser.open(auth_url)

    # Wait for callback
    print("\nWaiting for authorization...")
    client = receive_connection()
    data = client.recv(1024).decode('utf-8')

    # Extract code from callback
    param_tokens = data.split(' ', 2)[1].split('?', 1)[1].split('&')
    params = {key: val for (key, val) in [token.split('=') for token in param_tokens]}

    if state != params['state']:
        send_message(client, "State mismatch. Please try again.")
        print("\n✗ Authorization failed: State mismatch")
        return

    if 'error' in params:
        send_message(client, f"Error: {params['error']}")
        print(f"\n✗ Authorization failed: {params['error']}")
        return

    # Get refresh token
    code = params['code']
    refresh_token = reddit.auth.authorize(code)

    send_message(client, "✓ Authorization successful! You can close this window and return to the terminal.")

    print(f"\n✓ Successfully authenticated as: {reddit.user.me()}")
    print(f"\nRefresh token (save this for future use): {refresh_token}")

    print("\nFetching all posts...")

    # Get all posts for the user
    posts_to_delete = []
    all_posts = []

    for post in reddit.user.me().submissions.new(limit=None):
        all_posts.append(post)
        should_delete, reason = should_delete_post(post)

        if should_delete:
            posts_to_delete.append({
                'post': post,
                'subreddit': post.subreddit.display_name,
                'reason': reason,
                'title': post.title[:100]
            })

    print(f"\nTotal posts: {len(all_posts)}")
    print(f"Posts to delete: {len(posts_to_delete)}")

    if not posts_to_delete:
        print("\nNo posts found matching deletion criteria.")
        return

    # Show sample of what will be deleted
    print("\n" + "="*80)
    print("SAMPLE OF POSTS TO BE DELETED (showing first 10):")
    print("="*80)
    for idx, item in enumerate(posts_to_delete[:10], 1):
        print(f"\n{idx}. r/{item['subreddit']}")
        print(f"   Reason: {item['reason']}")
        print(f"   Title: {item['title']}...")

    if len(posts_to_delete) > 10:
        print(f"\n... and {len(posts_to_delete) - 10} more posts")

    print("\n" + "="*80)
    print(f"\nProceeding to delete {len(posts_to_delete)} posts...")
    sys.stdout.flush()

    # Delete posts
    print("\nDeleting posts...")
    sys.stdout.flush()
    deleted_count = 0

    for idx, item in enumerate(posts_to_delete, 1):
        try:
            item['post'].delete()
            deleted_count += 1
            print(f"[{idx}/{len(posts_to_delete)}] Deleted from r/{item['subreddit']}: {item['title'][:60]}...")
            sys.stdout.flush()
            time.sleep(2)  # Rate limiting - be nice to Reddit's API
        except Exception as e:
            print(f"[{idx}/{len(posts_to_delete)}] ERROR deleting from r/{item['subreddit']}: {e}")
            sys.stdout.flush()

    print(f"\n{'='*80}")
    print(f"Deletion complete! Deleted {deleted_count} out of {len(posts_to_delete)} posts.")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
