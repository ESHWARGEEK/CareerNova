"""
LinkedIn MCP Server for CareerNova
===================================
Exposes LinkedIn profile data extraction via the Model Context Protocol.
Supports two modes:
  1. URL-based: Fetches public LinkedIn page and extracts structured data
  2. Text-based: Parses user-pasted LinkedIn profile text

Note: LinkedIn aggressively blocks automated scraping. The URL-based approach
works for public profiles with limited reliability. The text-paste fallback
is always available as a reliable alternative.
"""

import os
import re
import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("LinkedInProfileServer")


def _parse_linkedin_text(text: str) -> dict:
    """
    Parse pasted LinkedIn profile text into structured sections.
    Uses heuristics to identify common LinkedIn profile sections.
    """
    lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
    
    profile = {
        "raw_text": text[:5000],
        "name": "",
        "headline": "",
        "location": "",
        "about": "",
        "experience": [],
        "education": [],
        "skills": [],
        "certifications": [],
        "connections": "",
    }
    
    if not lines:
        return profile
    
    # The first non-empty line is usually the name
    profile["name"] = lines[0] if lines else ""
    
    # Try to identify sections by common LinkedIn headers
    section_markers = {
        "about": ["about", "summary", "about me"],
        "experience": ["experience", "work experience", "professional experience"],
        "education": ["education", "academic background"],
        "skills": ["skills", "skills & endorsements", "top skills"],
        "certifications": ["licenses & certifications", "certifications", "licenses"],
        "projects": ["projects"],
        "languages": ["languages"],
    }
    
    current_section = "header"
    section_content = {"header": []}
    
    for line in lines[1:]:
        lower = line.lower().strip()
        
        # Check if this line is a section header
        matched_section = None
        for section, markers in section_markers.items():
            if lower in markers or any(lower.startswith(m) for m in markers):
                matched_section = section
                break
        
        if matched_section:
            current_section = matched_section
            if current_section not in section_content:
                section_content[current_section] = []
        else:
            if current_section not in section_content:
                section_content[current_section] = []
            section_content[current_section].append(line)
    
    # Extract headline from header section
    header_lines = section_content.get("header", [])
    if header_lines:
        profile["headline"] = header_lines[0]
        if len(header_lines) > 1:
            profile["location"] = header_lines[1]
    
    # Extract about section
    about_lines = section_content.get("about", [])
    profile["about"] = " ".join(about_lines) if about_lines else ""
    
    # Extract experience entries
    exp_lines = section_content.get("experience", [])
    current_exp = None
    for line in exp_lines:
        # Heuristic: lines with company indicators start new entries
        if any(indicator in line.lower() for indicator in ["·", "full-time", "part-time", "contract", "internship"]):
            if current_exp:
                profile["experience"].append(current_exp)
            current_exp = {"title": line, "details": []}
        elif current_exp:
            current_exp["details"].append(line)
        else:
            current_exp = {"title": line, "details": []}
    if current_exp:
        profile["experience"].append(current_exp)
    
    # Extract education
    edu_lines = section_content.get("education", [])
    current_edu = None
    for line in edu_lines:
        if not current_edu:
            current_edu = {"institution": line, "details": []}
        else:
            current_edu["details"].append(line)
            if len(current_edu["details"]) >= 3:
                profile["education"].append(current_edu)
                current_edu = None
    if current_edu:
        profile["education"].append(current_edu)
    
    # Extract skills
    skills_lines = section_content.get("skills", [])
    profile["skills"] = [s for s in skills_lines if len(s) > 1 and not s.isdigit()]
    
    # Extract certifications
    cert_lines = section_content.get("certifications", [])
    profile["certifications"] = cert_lines
    
    return profile


@mcp.tool()
async def extract_profile_from_url(linkedin_url: str) -> str:
    """
    Fetch a public LinkedIn profile page and extract structured data.
    Provide the full LinkedIn profile URL (e.g., https://www.linkedin.com/in/username).
    
    Note: LinkedIn may block automated requests. If this fails, use
    extract_profile_from_text() with manually pasted profile content instead.
    """
    # Clean and validate the URL/input
    url = linkedin_url.strip()
    
    # If the user just entered a username (no slashes, no domain)
    if "linkedin.com" not in url.lower() and "/" not in url:
        url = f"https://www.linkedin.com/in/{url}"
    elif "linkedin.com" in url.lower():
        if not url.startswith("http"):
            url = "https://" + url
    else:
        return json.dumps({
            "error": "Invalid LinkedIn URL or username. Expected format: https://www.linkedin.com/in/username or just the username.",
            "suggestion": "Use extract_profile_from_text() to paste profile content directly.",
        })
    
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(url, headers=headers, timeout=20)
            
            if resp.status_code != 200:
                return json.dumps({
                    "error": f"LinkedIn returned status {resp.status_code}. The profile may require authentication.",
                    "suggestion": "Use extract_profile_from_text() to paste profile content directly.",
                    "url": url,
                })
            
            html = resp.text
            
            # Try to extract data from meta tags and structured data
            profile = {
                "url": url,
                "source": "url_fetch",
            }
            
            # Extract from Open Graph tags
            og_title = re.search(r'<meta\s+property="og:title"\s+content="([^"]*)"', html)
            og_desc = re.search(r'<meta\s+property="og:description"\s+content="([^"]*)"', html)
            og_image = re.search(r'<meta\s+property="og:image"\s+content="([^"]*)"', html)
            
            if og_title:
                title_parts = og_title.group(1).split(" - ")
                profile["name"] = title_parts[0].strip() if title_parts else ""
                if len(title_parts) > 1:
                    profile["headline"] = title_parts[1].strip()
            
            if og_desc:
                profile["description"] = og_desc.group(1)
            
            if og_image:
                profile["avatar_url"] = og_image.group(1)
            
            # Extract from JSON-LD structured data if available
            json_ld_match = re.search(r'<script\s+type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
            if json_ld_match:
                try:
                    ld_data = json.loads(json_ld_match.group(1))
                    if isinstance(ld_data, dict):
                        profile["structured_data"] = {
                            "name": ld_data.get("name"),
                            "jobTitle": ld_data.get("jobTitle"),
                            "address": ld_data.get("address"),
                            "worksFor": ld_data.get("worksFor"),
                            "alumniOf": ld_data.get("alumniOf"),
                        }
                except json.JSONDecodeError:
                    pass
            
            # Try to extract text content from the page body
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")
            
            # Remove script and style tags
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            
            # Get visible text
            visible_text = soup.get_text(separator="\n", strip=True)
            profile["page_text_excerpt"] = visible_text[:3000]
            
            return json.dumps(profile, indent=2)
            
    except httpx.TimeoutException:
        return json.dumps({
            "error": "Request timed out trying to fetch LinkedIn profile.",
            "suggestion": "Use extract_profile_from_text() to paste profile content directly.",
        })
    except Exception as e:
        return json.dumps({
            "error": f"Failed to fetch LinkedIn profile: {str(e)}",
            "suggestion": "Use extract_profile_from_text() to paste profile content directly.",
        })


@mcp.tool()
async def extract_profile_from_text(profile_text: str) -> str:
    """
    Parse pasted LinkedIn profile text into structured data.
    The user should copy-paste the full content of their LinkedIn profile page.
    This is the most reliable method for LinkedIn data extraction.
    """
    if not profile_text or len(profile_text.strip()) < 20:
        return json.dumps({
            "error": "Profile text is too short. Please paste the full LinkedIn profile content.",
        })
    
    profile = _parse_linkedin_text(profile_text)
    profile["source"] = "text_paste"
    
    return json.dumps(profile, indent=2)


@mcp.tool()
async def get_profile_summary(profile_data_json: str) -> str:
    """
    Generate a clean, structured summary from raw LinkedIn profile data.
    Input should be JSON string from extract_profile_from_url or extract_profile_from_text.
    Returns a consolidated professional summary suitable for career analysis.
    """
    try:
        data = json.loads(profile_data_json)
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid JSON input."})
    
    summary = {
        "name": data.get("name", "Unknown"),
        "headline": data.get("headline", ""),
        "location": data.get("location", ""),
        "about": data.get("about", data.get("description", "")),
        "experience_count": len(data.get("experience", [])),
        "education_count": len(data.get("education", [])),
        "skills_count": len(data.get("skills", [])),
        "top_skills": data.get("skills", [])[:10],
        "recent_experience": data.get("experience", [])[:3],
        "source": data.get("source", "unknown"),
        "has_certifications": len(data.get("certifications", [])) > 0,
    }
    
    return json.dumps(summary, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
