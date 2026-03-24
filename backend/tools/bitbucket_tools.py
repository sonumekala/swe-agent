"""
Bitbucket integration tools for APEX Agent.
Reads repos, files, and branches from internal Bitbucket over VPN.
"""

import os
import base64
from atlassian import Bitbucket
from langchain_core.tools import tool


def _get_client() -> Bitbucket:
    return Bitbucket(
        url=os.environ["BITBUCKET_URL"],
        username=os.environ["BITBUCKET_USERNAME"],
        password=os.environ["BITBUCKET_PASSWORD"],
        verify_ssl=False,
    )


@tool
def bitbucket_list_repos(project_key: str = "") -> str:
    """
    List all repositories in a Bitbucket project.
    Use this to discover what codebases exist in a project.
    If no project_key given, uses the default from config.
    """
    try:
        client = _get_client()
        key = project_key.strip() or os.environ.get("BITBUCKET_PROJECT_KEY", "")
        repos = list(client.repo_list(key))
        if not repos:
            return f"No repos found in project '{key}'."
        lines = [f"Repos in project '{key}':\n"]
        for r in repos:
            slug = r.get("slug", "")
            desc = r.get("description", "")
            lines.append(f"• {slug}  — {desc}")
        return "\n".join(lines)
    except Exception as e:
        return f"Bitbucket list repos error: {e}"


@tool
def bitbucket_browse_repo(repo_slug: str, path: str = "", project_key: str = "") -> str:
    """
    Browse files and folders inside a Bitbucket repository.
    Use this to understand the structure of an existing service
    before generating new code that follows the same conventions.
    path defaults to the root. Example path: 'src/main/java/com/jpmc'
    """
    try:
        client = _get_client()
        key = project_key.strip() or os.environ.get("BITBUCKET_PROJECT_KEY", "")
        items = client.get_content_of_file(key, repo_slug, path or "/")
        if isinstance(items, dict) and "values" in items:
            entries = items["values"]
        elif isinstance(items, list):
            entries = items
        else:
            return str(items)[:3000]
        lines = [f"Contents of '{path or '/'}' in {repo_slug}:\n"]
        for e in entries[:40]:
            kind = "📁" if e.get("type") == "DIRECTORY" else "📄"
            lines.append(f"  {kind} {e.get('path', {}).get('toString', e.get('name','?'))}")
        return "\n".join(lines)
    except Exception as e:
        return f"Bitbucket browse error: {e}"


@tool
def bitbucket_read_file(repo_slug: str, file_path: str, project_key: str = "", branch: str = "main") -> str:
    """
    Read the raw content of a specific file from a Bitbucket repository.
    Use this to study existing code patterns, pom.xml dependencies,
    application.yml config, or any reference implementation before
    generating new code that matches the team's conventions.
    """
    try:
        client = _get_client()
        key = project_key.strip() or os.environ.get("BITBUCKET_PROJECT_KEY", "")
        content = client.get_content_of_file(key, repo_slug, file_path, at=branch)
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="replace")
        elif not isinstance(content, str):
            content = str(content)
        # cap large files
        if len(content) > 10000:
            content = content[:10000] + "\n\n... [truncated — file too large]"
        return f"=== {repo_slug}/{file_path} ===\n\n{content}"
    except Exception as e:
        return f"Bitbucket read file error: {e}"


@tool
def bitbucket_search_code(query: str, repo_slug: str = "", project_key: str = "") -> str:
    """
    Search for code snippets or file names across Bitbucket repositories.
    Use this to find existing implementations of patterns (e.g. 'KafkaProducer',
    '@RestController', 'application.yml', 'Dockerfile') to reuse conventions.
    """
    try:
        client = _get_client()
        key = project_key.strip() or os.environ.get("BITBUCKET_PROJECT_KEY", "")
        # Bitbucket Server code search
        params = {"query": query, "limit": 10}
        if repo_slug:
            params["repositorySlug"] = repo_slug
        if key:
            params["projectKey"] = key
        resp = client._session.get(
            f"{os.environ['BITBUCKET_URL']}/rest/search/1.0/search",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()
        hits = data.get("code", {}).get("values", [])
        if not hits:
            return f"No code search results for '{query}'."
        lines = [f"Code search results for '{query}':\n"]
        for h in hits[:8]:
            repo  = h.get("file", {}).get("components", {}).get("repository", {}).get("slug", "?")
            fpath = h.get("file", {}).get("components", {}).get("path", "?")
            lines.append(f"• {repo}/{fpath}")
            for line in h.get("pathMatches", [])[:2]:
                lines.append(f"    {line.get('line','')}: {line.get('text','')[:120]}")
        return "\n".join(lines)
    except Exception as e:
        return f"Bitbucket code search error: {e}"
