#!/usr/bin/env python3
"""
Reddit Comment Cleanup Script (OAuth version)
Deletes comments from specified subreddits and topics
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

# Subreddits to DELETE comments from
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

def should_delete_comment(comment):
    """
    Determine if a comment should be deleted based on subreddit and content
    """
    # Check subreddit
    subreddit_name = comment.subreddit.display_name.lower()
    if subreddit_name in DELETE_SUBREDDITS:
        return True, f"subreddit: r/{subreddit_name}"

    # Check content for keywords
    comment_text = comment.body.lower()
    for keyword in DELETE_KEYWORDS:
        if keyword.lower() in comment_text:
            return True, f"keyword: {keyword}"

    return False, None

def main():
    print("="*80)
    print("Reddit Comment Cleanup - OAuth Authentication")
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

    print("\nFetching all comments...")

    # Get all comments for the user
    comments_to_delete = []
    all_comments = []

    for comment in reddit.user.me().comments.new(limit=None):
        all_comments.append(comment)
        should_delete, reason = should_delete_comment(comment)

        if should_delete:
            comments_to_delete.append({
                'comment': comment,
                'subreddit': comment.subreddit.display_name,
                'reason': reason,
                'preview': comment.body[:100]
            })

    print(f"\nTotal comments: {len(all_comments)}")
    print(f"Comments to delete: {len(comments_to_delete)}")

    if not comments_to_delete:
        print("\nNo comments found matching deletion criteria.")
        return

    # Show sample of what will be deleted
    print("\n" + "="*80)
    print("SAMPLE OF COMMENTS TO BE DELETED (showing first 10):")
    print("="*80)
    for idx, item in enumerate(comments_to_delete[:10], 1):
        print(f"\n{idx}. r/{item['subreddit']}")
        print(f"   Reason: {item['reason']}")
        print(f"   Preview: {item['preview']}...")

    if len(comments_to_delete) > 10:
        print(f"\n... and {len(comments_to_delete) - 10} more comments")

    print("\n" + "="*80)
    print(f"\nProceeding to delete {len(comments_to_delete)} comments...")
    sys.stdout.flush()

    # Delete comments
    print("\nDeleting comments...")
    sys.stdout.flush()
    deleted_count = 0

    for idx, item in enumerate(comments_to_delete, 1):
        try:
            item['comment'].delete()
            deleted_count += 1
            print(f"[{idx}/{len(comments_to_delete)}] Deleted from r/{item['subreddit']}")
            sys.stdout.flush()
            time.sleep(2)  # Rate limiting - be nice to Reddit's API
        except Exception as e:
            print(f"[{idx}/{len(comments_to_delete)}] ERROR deleting from r/{item['subreddit']}: {e}")
            sys.stdout.flush()

    print(f"\n{'='*80}")
    print(f"Deletion complete! Deleted {deleted_count} out of {len(comments_to_delete)} comments.")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
