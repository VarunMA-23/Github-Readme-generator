import requests
import base64
from typing import List, Dict, Optional
import json
from datetime import datetime

class GitHubRepositoryExtractor:
    """
    Extract raw data from GitHub repositories.
    No language-specific parsing - just get the actual data.
    """
    
    def __init__(self, repo_url: str, api_token: Optional[str] = None):
        """
        Initialize with repo URL.
        
        Args:
            repo_url: GitHub URL like https://github.com/owner/repo
            api_token: Optional GitHub personal access token for higher rate limits
        """
        self.repo_url = repo_url.strip().rstrip('/')
        
        # Parse owner and repo name
        if 'github.com' not in repo_url:
            raise ValueError("Invalid GitHub URL")
        
        parts = repo_url.split('/')
        self.owner = parts[-2]
        self.repo_name = parts[-1]
        self.api_base = f"https://api.github.com/repos/{self.owner}/{self.repo_name}"
        
        self.headers = {'Accept': 'application/vnd.github.v3.raw+json'}
        if api_token:
            self.headers['Authorization'] = f'token {api_token}'
        
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def get_repo_info(self) -> Dict:
        """Get basic repository information"""
        try:
            response = self.session.get(self.api_base)
            response.raise_for_status()
            data = response.json()
            
            return {
                'name': data.get('name'),
                'full_name': data.get('full_name'),
                'description': data.get('description'),
                'url': data.get('html_url'),
                'homepage': data.get('homepage'),
                'stars': data.get('stargazers_count'),
                'forks': data.get('forks_count'),
                'watchers': data.get('watchers_count'),
                'open_issues': data.get('open_issues_count'),
                'created_at': data.get('created_at'),
                'updated_at': data.get('updated_at'),
                'pushed_at': data.get('pushed_at'),
                'size_kb': data.get('size'),
                'language': data.get('language'),
                'is_fork': data.get('fork'),
                'is_private': data.get('private'),
                'license': data.get('license', {}).get('name') if data.get('license') else None,
                'topics': data.get('topics', []),
                'default_branch': data.get('default_branch'),
            }
        except Exception as e:
            print(f"Error fetching repo info: {e}")
            return {}
    
    def get_languages(self) -> Dict[str, int]:
        """Get programming languages and their byte counts"""
        try:
            response = self.session.get(f"{self.api_base}/languages")
            response.raise_for_status()
            return response.json()  # Returns dict like {'Python': 50000, 'JavaScript': 30000}
        except Exception as e:
            print(f"Error fetching languages: {e}")
            return {}
    
    def get_commits_info(self, per_page: int = 50) -> Dict:
        """Get commit information"""
        try:
            response = self.session.get(
                f"{self.api_base}/commits",
                params={'per_page': per_page}
            )
            response.raise_for_status()
            commits = response.json()
            
            commit_info = {
                'total_commits': len(commits),
                'commits': []
            }
            
            for commit in commits:
                commit_info['commits'].append({
                    'sha': commit['sha'][:7],  # Short SHA
                    'message': commit['commit']['message'].split('\n')[0],  # First line only
                    'author': commit['commit']['author']['name'],
                    'date': commit['commit']['author']['date'],
                    'url': commit['html_url']
                })
            
            return commit_info
        except Exception as e:
            print(f"Error fetching commits: {e}")
            return {'total_commits': 0, 'commits': []}
    
    def get_contributors(self, per_page: int = 30) -> List[Dict]:
        """Get top contributors"""
        try:
            response = self.session.get(
                f"{self.api_base}/contributors",
                params={'per_page': per_page}
            )
            response.raise_for_status()
            
            contributors = []
            for contrib in response.json():
                contributors.append({
                    'name': contrib['login'],
                    'avatar_url': contrib['avatar_url'],
                    'contributions': contrib['contributions'],
                    'profile_url': contrib['html_url']
                })
            
            return contributors
        except Exception as e:
            print(f"Error fetching contributors: {e}")
            return []
    
    def get_tree(self, branch: Optional[str] = None) -> Dict:
        """
        Get repository tree structure.
        
        Returns:
            Dict with 'tree' containing all files/folders
        """
        if not branch:
            branch = self.get_repo_info().get('default_branch', 'main')
        
        try:
            response = self.session.get(
                f"{self.api_base}/git/trees/{branch}",
                params={'recursive': 1}
            )
            response.raise_for_status()
            
            tree_data = response.json()
            
            # Organize by type
            organized = {
                'files': [],  # All files as blobs
                'folders': [],
                'symlinks': []
            }
            
            for item in tree_data.get('tree', []):
                entry = {
                    'path': item['path'],
                    'type': item['type'],  # blob, tree, commit
                    'sha': item['sha'],
                    'size': item.get('size', 0),
                    'url': item.get('url')
                }
                
                if item['type'] == 'blob':
                    organized['files'].append(entry)
                elif item['type'] == 'tree':
                    organized['folders'].append(entry)
                elif item['type'] == 'commit':
                    organized['symlinks'].append(entry)
            
            return organized
        except Exception as e:
            print(f"Error fetching tree: {e}")
            return {'files': [], 'folders': [], 'symlinks': []}
    
    def get_file_content(self, file_path: str, branch: Optional[str] = None) -> Optional[str]:
        """
        Get raw content of any file.
        
        Args:
            file_path: Path to file in repo
            branch: Branch to fetch from (default: main/master)
            
        Returns:
            File content as string, or None if binary/error
        """
        if not branch:
            branch = self.get_repo_info().get('default_branch', 'main')
        
        try:
            # Use raw content endpoint
            response = requests.get(
                f"https://raw.githubusercontent.com/{self.owner}/{self.repo_name}/{branch}/{file_path}"
            )
            response.raise_for_status()
            
            # Try to decode as text
            try:
                return response.text
            except:
                return None  # Binary file
                
        except Exception as e:
            print(f"Error fetching {file_path}: {e}")
            return None
    
    def get_all_files_of_type(self, file_extension: str) -> List[Dict]:
        """
        Get all files with specific extension.
        
        Args:
            file_extension: e.g., '.py', '.js', '.json'
            
        Returns:
            List of file info dicts
        """
        tree = self.get_tree()
        matching_files = []
        
        for file_info in tree['files']:
            if file_info['path'].endswith(file_extension):
                matching_files.append(file_info)
        
        return matching_files
    
    def get_readme(self, branch: Optional[str] = None) -> Optional[str]:
        """Get README file content"""
        readme_names = ['README.md', 'README.rst', 'README.txt', 'README']
        
        if not branch:
            branch = self.get_repo_info().get('default_branch', 'main')
        
        for readme_name in readme_names:
            content = self.get_file_content(readme_name, branch)
            if content:
                return content
        
        return None
    
    def get_package_files(self) -> Dict[str, Optional[str]]:
        """
        Get common package/config files.
        Returns content of: package.json, requirements.txt, setup.py, Cargo.toml, etc.
        """
        common_files = [
            'package.json',
            'requirements.txt',
            'setup.py',
            'pyproject.toml',
            'Cargo.toml',
            'go.mod',
            'pom.xml',
            'build.gradle',
            'Gemfile',
            'Dockerfile',
            'docker-compose.yml',
            '.env.example',
            'Makefile',
            '.gitignore'
        ]
        
        package_data = {}
        
        for filename in common_files:
            content = self.get_file_content(filename)
            if content:
                package_data[filename] = content
        
        return package_data
    
    def get_config_and_build_files(self) -> Dict[str, Optional[str]]:
        """Get all config and build files"""
        config_patterns = [
            '.yaml', '.yml', '.json', '.toml', '.xml',
            'Dockerfile', 'docker-compose', 'Makefile',
            '.env', 'config', 'settings', 'manifest'
        ]
        
        tree = self.get_tree()
        config_files = {}
        
        for file_info in tree['files']:
            path = file_info['path']
            filename = path.split('/')[-1]
            
            # Check if it matches config patterns
            if any(pattern in filename.lower() for pattern in config_patterns):
                content = self.get_file_content(path)
                if content:
                    config_files[path] = content
        
        return config_files
    
    def get_all_data(self) -> Dict:
        """
        Get ALL data at once.
        Single call to retrieve everything needed for RAG.
        """
        print("Extracting repository data...")
        
        # Get basic info
        print("  → Fetching repo info...")
        repo_info = self.get_repo_info()
        
        print("  → Fetching languages...")
        languages = self.get_languages()
        
        print("  → Fetching commits...")
        commits = self.get_commits_info()
        
        print("  → Fetching contributors...")
        contributors = self.get_contributors()
        
        print("  → Fetching file tree...")
        tree = self.get_tree()
        
        print("  → Fetching README...")
        readme = self.get_readme()
        
        print("  → Fetching package files...")
        package_files = self.get_package_files()
        
        print("  → Fetching config files...")
        config_files = self.get_config_and_build_files()
        
        return {
            'metadata': repo_info,
            'languages': languages,
            'commits': commits,
            'contributors': contributors,
            'tree': tree,
            'readme': readme,
            'package_files': package_files,
            'config_files': config_files,
            'extraction_timestamp': datetime.now().isoformat()
        }
    
    def save_to_json(self, data: Dict, filename: str = None) -> str:
        """Save extracted data to JSON file"""
        if not filename:
            filename = f"{self.repo_name}_extracted_data.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Data saved to {filename}")
        return filename


# ============ USAGE EXAMPLE ============

if __name__ == "__main__":
    # Initialize
    extractor = GitHubRepositoryExtractor("https://github.com/torvalds/linux")
    
    # Option 1: Get everything
    print("\n=== EXTRACTING ALL DATA ===")
    all_data = extractor.get_all_data()
    
    # Print summary
    print("\n=== REPOSITORY SUMMARY ===")
    metadata = all_data['metadata']
    print(f"Name: {metadata['name']}")
    print(f"Description: {metadata['description']}")
    print(f"Stars: {metadata['stars']}")
    print(f"Forks: {metadata['forks']}")
    print(f"Language: {metadata['language']}")
    print(f"Total Commits: {all_data['commits']['total_commits']}")
    print(f"Contributors: {len(all_data['contributors'])}")
    
    print("\n=== LANGUAGES ===")
    for lang, bytes_count in all_data['languages'].items():
        print(f"  {lang}: {bytes_count} bytes")
    
    print("\n=== FILE STRUCTURE ===")
    print(f"Total Files: {len(all_data['tree']['files'])}")
    print(f"Total Folders: {len(all_data['tree']['folders'])}")
    
    print("\n=== RECENT COMMITS ===")
    for commit in all_data['commits']['commits'][:5]:
        print(f"  {commit['sha']} - {commit['message']} ({commit['author']})")
    
    print("\n=== TOP CONTRIBUTORS ===")
    for contrib in all_data['contributors'][:5]:
        print(f"  {contrib['name']}: {contrib['contributions']} contributions")
    
    # Option 2: Get specific files
    print("\n=== GETTING SPECIFIC FILES ===")
    
    # Get all Python files
    py_files = extractor.get_all_files_of_type('.py')
    print(f"Python files: {len(py_files)}")
    
    # Get config files
    config = extractor.get_config_and_build_files()
    print(f"Config files found: {list(config.keys())}")
    
    # Option 3: Get specific file content
    print("\n=== GETTING FILE CONTENT ===")
    readme_content = extractor.get_readme()
    if readme_content:
        print(f"README length: {len(readme_content)} characters")
        print(f"README preview: {readme_content[:200]}...")
    
    # Option 4: Save everything to JSON
    print("\n=== SAVING DATA ===")
    extractor.save_to_json(all_data)