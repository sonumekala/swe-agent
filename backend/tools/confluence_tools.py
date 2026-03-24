"""
Confluence integration tools for APEX Agent.
Connects to internal Confluence over VPN using username/password.
"""

import os
import re
from typing import Optional
from atlassian import Confluence
from bs4 import BeautifulSoup
from langchain_core.tools import tool


def _get_client() -> Confluence:
    return Confluence(
        url=os.environ["CONFLUENCE_URL"],
        username=os.environ["CONFLUENCE_USERNAME"],
        password=os.environ["CONFLUENCE_PASSWORD"],
        verify_ssl=False,          # common in corp networks with self-signed certs
    )


def _html_to_text(html: str) -> str:
    """Strip Confluence HTML to clean readable text."""
    soup = BeautifulSoup(html, "lxml")
    # remove nav / macro noise
    for tag in soup(["script", "style", "nav", "footer", "ac:structured-macro"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    # collapse blank lines
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:12000]   # cap to avoid token overflow


@tool
def confluence_search(query: str) -> str:
    """
    Search Confluence for pages matching the query.
    Use this when you need to find documentation, architecture specs,
    API contracts, runbooks, or engineering guides related to a topic.
    Returns a list of matching page titles and their URLs.
    """
    try:
        client = _get_client()
        space = os.environ.get("CONFLUENCE_SPACE_KEY", "")
        cql = f'text ~ "{query}" AND type = "page"'
        if space:
            cql += f' AND space = "{space}"'
        results = client.cql(cql, limit=8).get("results", [])
        if not results:
            return f"No Confluence pages found for: '{query}'"
        lines = [f"Found {len(results)} page(s) for '{query}':\n"]
        base = os.environ["CONFLUENCE_URL"].rstrip("/")
        for r in results:
            title = r["title"]
            page_id = r["id"]
            url = f"{base}/pages/viewpage.action?pageId={page_id}"
            lines.append(f"• [{title}] — {url}  (id={page_id})")
        return "\n".join(lines)
    except Exception as e:
        return f"Confluence search error: {e}"


@tool
def confluence_get_page(page_id_or_url: str) -> str:
    """
    Fetch the full content of a Confluence page by its page ID or URL.
    Use this after confluence_search to read the actual documentation,
    requirements, data models, or API specs on a page.
    Accepts either a numeric page ID or a full Confluence URL.
    """
    try:
        client = _get_client()

        # extract page ID from URL if needed
        page_id = page_id_or_url.strip()
        if not page_id.isdigit():
            match = re.search(r"pageId=(\d+)", page_id)
            if not match:
                # try title-based lookup
                match2 = re.search(r"/display/([^/]+)/(.+)", page_id)
                if match2:
                    space, title = match2.group(1), match2.group(2).replace("+", " ")
                    page = client.get_page_by_title(space=space, title=title, expand="body.storage")
                else:
                    return "Could not extract page ID from URL. Please provide the numeric pageId."
            else:
                page_id = match.group(1)
                page = client.get_page_by_id(page_id, expand="body.storage")
        else:
            page = client.get_page_by_id(page_id, expand="body.storage")

        title = page.get("title", "Untitled")
        html  = page.get("body", {}).get("storage", {}).get("value", "")
        text  = _html_to_text(html)
        return f"=== Confluence Page: {title} ===\n\n{text}"
    except Exception as e:
        return f"Confluence fetch error: {e}"


@tool
def confluence_get_child_pages(page_id: str) -> str:
    """
    List all child pages under a given Confluence page ID.
    Useful when a parent page is a section index (e.g. 'Java Services Handbook')
    and you want to discover sub-pages to read.
    """
    try:
        client = _get_client()
        children = client.get_page_child_by_type(page_id, type="page", limit=20)
        if not children:
            return f"No child pages found under page {page_id}."
        base = os.environ["CONFLUENCE_URL"].rstrip("/")
        lines = [f"Child pages of {page_id}:\n"]
        for c in children:
            url = f"{base}/pages/viewpage.action?pageId={c['id']}"
            lines.append(f"• [{c['title']}] id={c['id']} — {url}")
        return "\n".join(lines)
    except Exception as e:
        return f"Confluence child pages error: {e}"
