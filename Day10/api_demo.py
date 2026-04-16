"""
Day 10 Program 9: Third-party Package 'requests' + Error Handling
Explanation: 'requests' is not stdlib. Install with: pip install requests
requests.get fetches URL..json() parses JSON response. We use try/except for
network errors, timeout, bad status. Timeout=5 prevents hanging forever.
Shows how to safely use external APIs in your modules.
"""
try:
    import requests
except ImportError:
    print("Run: pip install requests")
    requests = None

def get_joke():
    # Uses free API: https://official-joke-api.appspot.com/random_joke
    if not requests:
        return "requests not installed"
    url = "https://official-joke-api.appspot.com/random_joke"
    try:
        resp = requests.get(url, timeout=5) # timeout prevents hang
        resp.raise_for_status() # Raises HTTPError for 4xx/5xx
        data = resp.json()
        return f"{data['setup']}... {data['punchline']}"
    except requests.exceptions.Timeout:
        return "Error: Request timed out"
    except requests.exceptions.RequestException as e:
        return f"Error: Network problem {e}"

def get_github_user(username):
    if not requests:
        return None
    url = f"https://api.github.com/users/{username}"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 404:
            return {"error": "User not found"}
        resp.raise_for_status()
        data = resp.json()
        return {
            "login": data["login"],
            "name": data.get("name"),
            "public_repos": data["public_repos"],
            "followers": data["followers"]
        }
    except requests.exceptions.RequestException:
        return {"error": "Network error"}

if __name__ == "__main__":
    print("Random joke:")
    print(get_joke())
    print("\nGitHub user torvalds:")
    print(get_github_user("torvalds"))