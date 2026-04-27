#!/usr/bin/env python3
"""
GitHub Profile Viewer - Fetch user info, repos, followers via GitHub API
Run: python github_profile_viewer.py
Set GITHUB_TOKEN env var to increase rate limit from 60/hr to 5000/hr
"""

import requests
import json
import sys
import textwrap
from typing import Dict, Any, List, Optional
from datetime import datetime
import os

API_URL = "https://api.github.com"
TOKEN = os.getenv("GITHUB_TOKEN", "")
HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "GitHubProfileViewer"
}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"

class GitHubAPIError(Exception):
    """Custom exception for API errors"""
    pass

def make_request(endpoint: str, params: Optional[Dict] = None) -> Any:
    """Make HTTP request to GitHub API with error handling"""
    url = f"{API_URL}/{endpoint}"
    try:
        response = requests.get(url, headers=HEADERS, params=params, timeout=10)

        # Check rate limit headers
        remaining = response.headers.get("X-RateLimit-Remaining")
        if remaining and int(remaining) < 5:
            reset = response.headers.get("X-RateLimit-Reset")
            reset_time = datetime.fromtimestamp(int(reset)).strftime("%H:%M:%S")
            print(f"Warning: Only {remaining} API requests left. Resets at {reset_time}")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            raise GitHubAPIError("User not found. Check the username.") from e
        elif response.status_code == 403:
            if "rate limit" in response.text.lower():
                raise GitHubAPIError("Rate limit exceeded. Add GITHUB_TOKEN or wait an hour.") from e
            raise GitHubAPIError("Access forbidden. Repo may be private.") from e
        elif response.status_code == 401:
            raise GitHubAPIError("Bad credentials. Check your GITHUB_TOKEN.") from e
        else:
            raise GitHubAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise GitHubAPIError("Can't connect to api.github.com. Check your internet.")
    except requests.exceptions.Timeout:
        raise GitHubAPIError("Request timed out. GitHub API might be slow.")
    except requests.exceptions.RequestException as e:
        raise GitHubAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise GitHubAPIError("Got invalid response from GitHub API.")

def get_user(username: str) -> Dict[str, Any]:
    """Fetch user profile data"""
    return make_request(f"users/{username}")

def get_repos(username: str, sort: str = "updated", per_page: int = 30) -> List[Dict[str, Any]]:
    """Fetch user repos. sort: created, updated, pushed, full_name"""
    params = {
        "sort": sort,
        "per_page": per_page,
        "type": "owner" # excludes forks by default
    }
    return make_request(f"users/{username}/repos", params)

def get_followers(username: str, per_page: int = 30) -> List[Dict[str, Any]]:
    """Fetch user followers"""
    params = {"per_page": per_page}
    return make_request(f"users/{username}/followers", params)

def get_following(username: str, per_page: int = 30) -> List[Dict[str, Any]]:
    """Fetch users this user follows"""
    params = {"per_page": per_page}
    return make_request(f"users/{username}/following", params)

def format_number(num: int) -> str:
    """Format large numbers with K/M suffix"""
    if num >= 1000000:
        return f"{num/1000000:.1f}M"
    elif num >= 1000:
        return f"{num/1000:.1f}K"
    return str(num)

def format_date(date_str: str) -> str:
    """Convert ISO date to readable format"""
    dt = datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")
    return dt.strftime("%b %d, %Y")

def display_user(user: Dict[str, Any]) -> None:
    """Pretty print user profile"""
    print("\n" + "=" * 80)
    print(f"GitHub Profile: @{user['login']}")
    print("=" * 80)
    print(f"Name: {user.get('name') or 'N/A'}")
    print(f"Bio: {user.get('bio') or 'N/A'}")
    print(f"Location: {user.get('location') or 'N/A'}")
    print(f"Company: {user.get('company') or 'N/A'}")
    print(f"Blog: {user.get('blog') or 'N/A'}")
    print(f"Twitter: @{user['twitter_username']}" if user.get('twitter_username') else "Twitter: N/A")
    print("-" * 80)
    print(f"Public Repos: {format_number(user['public_repos'])} | "
          f"Gists: {format_number(user['public_gists'])}")
    print(f"Followers: {format_number(user['followers'])} | "
          f"Following: {format_number(user['following'])}")
    print(f"Joined: {format_date(user['created_at'])}")
    print(f"Profile: {user['html_url']}")
    print("=" * 80 + "\n")

def display_repos(repos: List[Dict[str, Any]], limit: int = 10) -> None:
    """Display repo list with stats"""
    if not repos:
        print("No public repositories found.\n")
        return

    print(f"Repositories - Showing {min(len(repos), limit)} of {len(repos)}")
    print("-" * 80)

    for i, repo in enumerate(repos[:limit], 1):
        desc = repo.get('description') or 'No description'
        wrapped_desc = textwrap.fill(desc, width=76, initial_indent=" ",
                                    subsequent_indent=" ")
        lang = repo.get('language') or 'N/A'
        stars = format_number(repo['stargazers_count'])
        forks = format_number(repo['forks_count'])
        updated = format_date(repo['updated_at'])

        print(f"{i}. {repo['name']} {'[Fork]' if repo['fork'] else ''}")
        print(wrapped_desc)
        print(f" Lang: {lang} | Stars: {stars} | Forks: {forks} | Updated: {updated}")
        print(f" {repo['html_url']}")
        print()

def display_users(users: List[Dict[str, Any]], title: str, limit: int = 20) -> None:
    """Display followers or following list"""
    if not users:
        print(f"No {title.lower()} found.\n")
        return

    print(f"{title} - Showing {min(len(users), limit)} of {len(users)}")
    print("-" * 80)

    # Print in 2 columns
    for i in range(0, min(len(users), limit), 2):
        left = f"{i+1}. @{users[i]['login']}"
        right = f"{i+2}. @{users[i+1]['login']}" if i+1 < len(users) else ""
        print(f"{left:<38} {right}")
    print()

def run_cli() -> None:
    """Main CLI loop"""
    print("GitHub Profile Viewer")
    if TOKEN:
        print("Using authenticated requests - 5000/hour limit")
    else:
        print("Using unauthenticated requests - 60/hour limit. Set GITHUB_TOKEN to increase.")

    while True:
        print("\nOptions:")
        print("1. View profile")
        print("2. View profile + repos")
        print("3. View profile + followers")
        print("4. Full report - profile + repos + followers + following")
        print("5. Exit")

        try:
            choice = input("\nSelect [1-5]: ").strip()

            if choice == "5":
                print("Happy coding! Bye!")
                break

            if choice not in ("1", "2", "3", "4"):
                print("Invalid choice. Pick 1-5.")
                continue

            username = input("Enter GitHub username: ").strip()
            if not username:
                print("Username required.")
                continue

            # Always get user first
            user = get_user(username)
            display_user(user)

            if choice in ("2", "4"):
                sort = input("Sort repos by [updated/pushed/created/full_name, default=updated]: ").strip() or "updated"
                if sort not in ("updated", "pushed", "created", "full_name"):
                    sort = "updated"
                repos = get_repos(username, sort=sort, per_page=100)
                display_repos(repos, limit=15)

            if choice == "3":
                followers = get_followers(username, per_page=100)
                display_users(followers, "Followers", limit=30)

            if choice == "4":
                followers = get_followers(username, per_page=100)
                following = get_following(username, per_page=100)
                display_users(followers, "Followers", limit=20)
                display_users(following, "Following", limit=20)

        except GitHubAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. Keep shipping!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()