import os
import sys
import json
import base64
import requests
import datetime
import re
import concurrent.futures

# GraphQL endpoint
GRAPHQL_URL = "https://api.github.com/graphql"
# REST endpoint base
REST_URL = "https://api.github.com"

def get_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json"
    }

def fetch_graphql(query, variables, token, session=None):
    headers = get_headers(token)
    req = session if session else requests
    response = req.post(GRAPHQL_URL, json={'query': query, 'variables': variables}, headers=headers)
    response.raise_for_status()
    data = response.json()
    if 'errors' in data:
        print("GraphQL Errors:", data['errors'])
    return data.get('data', {})

def get_user_data_graphql(username, token, session=None):
    query = """
    query ($username: String!, $repoCursor: String) {
      user(login: $username) {
        login
        name
        email
        bio
        avatarUrl
        location
        websiteUrl
        twitterUsername
        company
        isHireable
        createdAt
        followers { totalCount }
        following { totalCount }
        publicRepositories: repositories(first: 100, after: $repoCursor, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
          totalCount
          pageInfo {
            hasNextPage
            endCursor
          }
          nodes {
            id
            name
            nameWithOwner
            description
            url
            homepageUrl
            isFork
            isArchived
            pushedAt
            createdAt
            updatedAt
            diskUsage
            primaryLanguage { name }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size, node { name } }
            }
            repositoryTopics(first: 10) {
              nodes { topic { name } }
            }
            licenseInfo { name }
            stargazerCount
            forkCount
            watchers { totalCount }
            issues(states: OPEN) { totalCount }
            closedIssues: issues(states: CLOSED) { totalCount }
            pullRequests(states: OPEN) { totalCount }
            closedPRs: pullRequests(states: CLOSED) { totalCount }
            defaultBranchRef {
              name
            }
            object(expression: "HEAD:README.md") {
              ... on Blob { text }
            }
          }
        }
        organizations(first: 10) {
          nodes {
            login
            avatarUrl
            description
          }
        }
        profileReadme: repository(name: $username) {
          object(expression: "HEAD:README.md") {
            ... on Blob { text }
          }
        }
      }
    }
    """
    
    variables = {"username": username, "repoCursor": None}
    all_repos = []
    user_data = None
    
    while True:
        data = fetch_graphql(query, variables, token, session)
        if not data or not data.get('user'):
            break
        
        if not user_data:
            user_data = data['user']
            all_repos.extend(data['user']['publicRepositories']['nodes'])
        else:
            all_repos.extend(data['user']['publicRepositories']['nodes'])
            
        page_info = data['user']['publicRepositories']['pageInfo']
        if page_info['hasNextPage']:
            variables['repoCursor'] = page_info['endCursor']
        else:
            break
            
    if user_data:
        user_data['all_repos'] = all_repos
        
    return user_data

def get_user_basic_rest(username, token, session=None):
    req = session if session else requests
    url = f"{REST_URL}/users/{username}"
    headers = get_headers(token)
    response = req.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    return {}

def get_repo_readme_rest(owner, repo_name, token, session=None):
    req = session if session else requests
    url = f"{REST_URL}/repos/{owner}/{repo_name}/readme"
    headers = get_headers(token)
    response = req.get(url, headers=headers)
    if response.status_code == 200:
        data = response.json()
        content = data.get('content', '')
        encoding = data.get('encoding', '')
        if encoding == 'base64' and content:
            try:
                return base64.b64decode(content).decode('utf-8')
            except Exception:
                pass
    return None

def get_repo_contributors_rest(owner, repo_name, token, session=None):
    req = session if session else requests
    url = f"{REST_URL}/repos/{owner}/{repo_name}/stats/contributors"
    headers = get_headers(token)
    response = req.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        if isinstance(data, list):
            contributors = []
            for item in data:
                author = item.get('author')
                if author:
                    contributors.append({
                        "login": author.get('login'),
                        "commits": item.get('total')
                    })
            return sorted(contributors, key=lambda x: x['commits'], reverse=True)
    return []

def get_repo_commit_activity_rest(owner, repo_name, token, session=None):
    req = session if session else requests
    url = f"{REST_URL}/repos/{owner}/{repo_name}/stats/commit_activity"
    headers = get_headers(token)
    response = req.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        if isinstance(data, list):
            activity = []
            for item in data:
                week_start = datetime.datetime.fromtimestamp(item.get('week'), tz=datetime.timezone.utc).strftime('%Y-%m-%d')
                activity.append({
                    "week": week_start,
                    "commits": item.get('total')
                })
            return activity
    return []

def extract_links_from_readme(readme_text):
    if not readme_text:
        return {"linkedin": None, "portfolio": None, "other_links": []}
        
    pattern = r'\[.*?\]\((https?://.*?)\)'
    links = re.findall(pattern, readme_text)
    
    linkedin = None
    other_links = []
    
    for link in links:
        if 'linkedin.com' in link:
            linkedin = link
        else:
            other_links.append(link)
            
    return {
        "linkedin": linkedin,
        "portfolio": None,
        "other_links": list(set(other_links))
    }

def process_single_repo(repo, username, token, session):
    print(f"Processing repository: {repo['name']}...")
    
    repo_languages = {}
    languages_aggregate_local = {}
    for lang_edge in repo.get('languages', {}).get('edges', []):
        lang_name = lang_edge['node']['name']
        size = lang_edge['size']
        repo_languages[lang_name] = size
        languages_aggregate_local[lang_name] = size
        
    total_repo_lang_size = sum(repo_languages.values())
    repo_languages_pct = {}
    if total_repo_lang_size > 0:
        for k, v in repo_languages.items():
            repo_languages_pct[k] = round((v / total_repo_lang_size) * 100, 1)

    topics = [t['topic']['name'] for t in repo.get('repositoryTopics', {}).get('nodes', [])]
    
    contributors = get_repo_contributors_rest(username, repo['name'], token, session)
    commit_activity = get_repo_commit_activity_rest(username, repo['name'], token, session)
    
    readme_raw = None
    if repo.get('object'):
        readme_raw = repo['object'].get('text')
    if not readme_raw:
        readme_raw = get_repo_readme_rest(username, repo['name'], token, session)
        
    repo_data = {
        "id": repo['id'],
        "name": repo['name'],
        "full_name": repo['nameWithOwner'],
        "description": repo['description'],
        "url": repo['url'],
        "homepage": repo['homepageUrl'],
        "primary_language": repo.get('primaryLanguage', {}).get('name') if repo.get('primaryLanguage') else None,
        "languages": repo_languages_pct,
        "topics": topics,
        "license": repo.get('licenseInfo', {}).get('name') if repo.get('licenseInfo') else None,
        "stars": repo['stargazerCount'],
        "forks": repo['forkCount'],
        "watchers": repo['watchers']['totalCount'] if repo.get('watchers') else 0,
        "open_issues": repo['issues']['totalCount'] if repo.get('issues') else 0,
        "size_kb": repo['diskUsage'],
        "is_fork": repo['isFork'],
        "is_archived": repo['isArchived'],
        "default_branch": repo.get('defaultBranchRef', {}).get('name') if repo.get('defaultBranchRef') else None,
        "created_at": repo['createdAt'],
        "updated_at": repo['updatedAt'],
        "pushed_at": repo['pushedAt'],
        "readme_raw": readme_raw,
        "contributors": contributors,
        "contributors_count": len(contributors),
        "issues": {
            "open": repo['issues']['totalCount'] if repo.get('issues') else 0,
            "closed": repo['closedIssues']['totalCount'] if repo.get('closedIssues') else 0
        },
        "pull_requests": {
            "open": repo['pullRequests']['totalCount'] if repo.get('pullRequests') else 0,
            "closed": repo['closedPRs']['totalCount'] if repo.get('closedPRs') else 0
        },
        "commit_activity_last_52_weeks": commit_activity
    }
    
    return repo_data, languages_aggregate_local

def build_github_profile_data(username, token):
    session = requests.Session()
    
    print(f"Fetching GraphQL data for {username}...")
    user_data = get_user_data_graphql(username, token, session)
    if not user_data:
        raise Exception(f"Could not fetch data for user {username}")
        
    basic_rest_user = get_user_basic_rest(username, token, session)
        
    created_at_dt = datetime.datetime.strptime(user_data['createdAt'], "%Y-%m-%dT%H:%M:%SZ")
    days_on_github = (datetime.datetime.utcnow() - created_at_dt).days
    years_on_github = round(days_on_github / 365.25, 1)
    
    profile_readme_text = None
    if user_data.get('profileReadme') and user_data['profileReadme'].get('object'):
        profile_readme_text = user_data['profileReadme']['object'].get('text')
    if not profile_readme_text:
        profile_readme_text = get_repo_readme_rest(username, username, token, session)
        
    links_data = extract_links_from_readme(profile_readme_text)
    
    processed_repos = []
    languages_aggregate = {}
    
    all_repos = user_data.get('all_repos', [])
    
    # Process repositories concurrently to speed up REST API calls
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(process_single_repo, repo, username, token, session) for repo in all_repos]
        
        for future in concurrent.futures.as_completed(futures):
            try:
                repo_data, local_lang_agg = future.result()
                processed_repos.append(repo_data)
                
                # Merge local language aggregate into global
                for lang, size in local_lang_agg.items():
                    languages_aggregate[lang] = languages_aggregate.get(lang, 0) + size
            except Exception as e:
                print(f"Error processing a repo: {e}")
                
    # Sort repos by pushed_at descending (same as GraphQL order)
    processed_repos.sort(key=lambda x: x['pushed_at'] if x['pushed_at'] else '', reverse=True)

    total_aggregate_size = sum(languages_aggregate.values())
    languages_aggregate_pct = {}
    if total_aggregate_size > 0:
        for k, v in languages_aggregate.items():
            languages_aggregate_pct[k] = round((v / total_aggregate_size) * 100, 1)

    final_data = {
        "$schema": "github-readme-builder-internal-schema-v1-rest-only",
        "meta": {
            "username": username,
            "generated_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "data_source": ["graphql", "rest_api"],
            "cache_expiry_hours": 24
        },
        "profile": {
            "username": user_data['login'],
            "display_name": user_data['name'],
            "bio": user_data['bio'],
            "avatar_url": user_data['avatarUrl'],
            "location": user_data['location'],
            "website": user_data['websiteUrl'],
            "twitter_username": user_data['twitterUsername'],
            "company": user_data['company'],
            "email_public": user_data.get('email'),
            "hireable": user_data['isHireable'],
            "followers_count": user_data['followers']['totalCount'],
            "following_count": user_data['following']['totalCount'],
            "public_repos_count": user_data['publicRepositories']['totalCount'],
            "public_gists_count": basic_rest_user.get('public_gists', 0),
            "account_created_at": user_data['createdAt'],
            "years_on_github": years_on_github
        },
        "organizations": [
            {
                "login": org.get('login'),
                "avatar_url": org.get('avatarUrl'),
                "description": org.get('description')
            } for org in user_data.get('organizations', {}).get('nodes', [])
        ],
        "social": {
            "blog": user_data['websiteUrl'],
            "twitter": f"https://twitter.com/{user_data['twitterUsername']}" if user_data['twitterUsername'] else None,
            "linkedin": links_data['linkedin'],
            "portfolio": links_data['portfolio'],
            "other_links_from_profile_readme": links_data['other_links']
        },
        "repositories": processed_repos,
        "languages_aggregate": languages_aggregate_pct
    }
    
    return final_data

class Runnable:
    """Base class for custom runnables."""
    def invoke(self, input_data):
        raise NotImplementedError

    def __or__(self, other):
        return RunnableSequence(self, other)

class RunnableSequence(Runnable):
    """Represents a sequence of runnables piped together."""
    def __init__(self, first, second):
        self.first = first
        self.second = second

    def invoke(self, input_data):
        return self.second.invoke(self.first.invoke(input_data))

class InfoCollectorRunnable(Runnable):
    """
    A runnable that takes a GitHub username, collects profile and repo data, 
    and outputs the parsed data dictionary.
    """
    def __init__(self, token=None):
        self.token = token or os.environ.get("GITHUB_TOKEN")

    def invoke(self, input_data):
        if not self.token:
            raise ValueError("GitHub Token must be provided either on init or via GITHUB_TOKEN env variable.")
            
        # Extract username from input_data
        if isinstance(input_data, dict) and "username" in input_data:
            username = input_data["username"]
        elif isinstance(input_data, str):
            username = input_data
        else:
            raise ValueError("Input to InfoCollectorRunnable must be a dictionary with a 'username' key, or a string representing the username.")

        try:
            return build_github_profile_data(username, self.token)
        except requests.exceptions.HTTPError as e:
            if getattr(e.response, 'status_code', None) in [502, 504]:
                print("\n" + "="*40)
                print(f" ⚠️  SORRY! The profile '{username}' is too massive.")
                print(" GitHub's servers timed out while trying to calculate their huge statistics.")
                print(" Please try a different profile.")
                print("="*40 + "\n")
                sys.exit(1)
            else:
                raise e

if __name__ == "__main__":
    import sys
    from dotenv import load_dotenv
    
    load_dotenv()
    
    if len(sys.argv) < 2:
        print("Usage: python info_collector.py <github_username>")
        sys.exit(1)
        
    username_input = sys.argv[1]
    
    # Check if token is available
    if not os.environ.get("GITHUB_TOKEN"):
        print("Please set GITHUB_TOKEN environment variable.")
        sys.exit(1)
        
    try:
        # Example of how it functions as a Runnable
        collector = InfoCollectorRunnable()
        
        # A mock next step in the chain
        class PrintSummaryRunnable(Runnable):
            def invoke(self, input_data):
                meta = input_data.get('meta', {})
                profile = input_data.get('profile', {})
                print(f"--- Output from Chained Runnable ---")
                print(f"Successfully processed data for {profile.get('display_name')} ({meta.get('username')})")
                print(f"Total public repos processed: {len(input_data.get('repositories', []))}")
                return input_data
        
        # Chain the runnables using the pipe operator
        chain = collector | PrintSummaryRunnable()
        
        print(f"Invoking chain for user: {username_input}...")
        
        # Invoke the chain
        result = chain.invoke({"username": username_input})
        
        # Notice we are no longer dumping to a JSON file here.
        # The result is ready to be consumed by the next component.
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
