"""Free, API-key-free web search for SureAI.

Uses public endpoints (Bing HTML results, DuckDuckGo Instant Answer API,
Wikipedia API) and never requires a paid key. Best effort: if the network is
unavailable, search simply returns an empty list and chat still works offline.
"""

from __future__ import annotations

import base64
import html
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import requests

TIMEOUT = 5
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 SureAI/1.0",
}
WIKI_HEADERS = {
    "User-Agent": "SureAI/1.0 (local open-source chat app; non-commercial research)",
}
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "in", "on",
    "for", "with", "at", "by", "from", "and", "or", "what", "who", "when", "where",
    "how", "why", "ka", "ki", "ke", "me", "hai", "hain", "kya", "aaj", "kal",
}
WEATHER_TRIGGER = re.compile(r"\b(weather|mausam|temperature|forecast|rain|barish)\b", re.IGNORECASE)
WMO_CONDITIONS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Freezing fog", 51: "Light drizzle", 53: "Drizzle",
    55: "Heavy drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 80: "Rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail",
}

WEB_TRIGGER = re.compile(
    r"\b("
    r"latest|current|today|news|weather|forecast|price|prices|cost|rate|rates|"
    r"recent|update|updated|updates|202[4-9]|score|scores|result|results|"
    r"release|version|schedule|election|stock|stocks|fact|facts|"
    r"who is|what happened|when did|where is|how many people|"
    r"search|google|internet|web|online|lookup|look up|find out"
    r")\b"
    r"|aaj|kal|taaza|taz[aá]|khabar|kabar|mausam|mosam|barish"
    r"|search\s*karo|google\s*karo|internet\s*se|web\s*se",
    re.IGNORECASE,
)


def _clean(text: str | None) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = text.replace("\ufffd", " ")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*Read more\s*$", "", text, flags=re.IGNORECASE)
    return text.strip()


def _decode_bing_url(url: str) -> str:
    """Bing wraps outgoing links in a base64 redirect parameter."""
    decoded = html.unescape(url)
    match = re.search(r"[?&]u=a1([A-Za-z0-9_-]+)", decoded)
    if match:
        encoded = match.group(1)
        encoded += "=" * (-len(encoded) % 4)
        try:
            target = base64.urlsafe_b64decode(encoded).decode("utf-8")
            if target.startswith("http"):
                return target
        except (ValueError, UnicodeDecodeError):
            pass
    return decoded


def _request_json(
    url: str, params: dict[str, Any], headers: dict[str, str] | None = None
) -> dict[str, Any]:
    response = requests.get(url, params=params, headers=headers or HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    data = response.json()
    return data if isinstance(data, dict) else {}


def _query_tokens(query: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9\u0900-\u097f]{2,}", query.lower())
    return {token for token in tokens if token not in STOPWORDS}


def _relevance(item: dict[str, str], tokens: set[str]) -> int:
    text = f"{item['title']} {item['snippet']}".lower()
    return sum(1 for token in tokens if token in text)


def _bing_results(query: str, limit: int) -> list[dict[str, str]]:
    response = requests.get(
        "https://www.bing.com/search",
        params={"q": query},
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    response.raise_for_status()

    results: list[dict[str, str]] = []
    for block in response.text.split('<li class="b_algo"')[1 : limit + 4]:
        link = re.search(
            r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            block,
            re.S,
        )
        if not link:
            continue
        snippet = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        title = _clean(link.group(2))
        description = _clean(snippet.group(1)) if snippet else ""
        if not title:
            continue
        results.append(
            {
                "title": title,
                "url": _decode_bing_url(link.group(1)),
                "snippet": description,
                "source": "Bing",
            }
        )
        if len(results) >= limit:
            break
    return results


def _duckduckgo_results(query: str, limit: int) -> list[dict[str, str]]:
    data = _request_json(
        "https://api.duckduckgo.com/",
        {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
    )

    results: list[dict[str, str]] = []
    abstract = _clean(data.get("AbstractText"))
    if abstract:
        results.append(
            {
                "title": _clean(data.get("Heading") or data.get("AbstractTopic") or query),
                "url": data.get("AbstractURL") or "https://duckduckgo.com/",
                "snippet": abstract,
                "source": "DuckDuckGo",
            }
        )

    answer = _clean(data.get("Answer"))
    if answer:
        results.insert(
            0,
            {
                "title": query,
                "url": "https://duckduckgo.com/",
                "snippet": answer,
                "source": "DuckDuckGo",
            },
        )

    for topic in data.get("RelatedTopics", []):
        if not isinstance(topic, dict):
            continue
        text = _clean(topic.get("Text"))
        if not text:
            continue
        results.append(
            {
                "title": text.split(" - ")[0][:100],
                "url": topic.get("FirstURL") or "https://duckduckgo.com/",
                "snippet": text,
                "source": "DuckDuckGo",
            }
        )
        if len(results) >= limit:
            break

    return results[:limit]


def _wikipedia_results(query: str, limit: int) -> list[dict[str, str]]:
    data = _request_json(
        "https://en.wikipedia.org/w/api.php",
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": limit,
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "format": "json",
        },
        headers=WIKI_HEADERS,
    )
    pages = data.get("query", {}).get("pages", {})
    ordered = sorted(pages.values(), key=lambda page: page.get("index", 99))
    results = []
    for page in ordered[:limit]:
        extract = _clean(page.get("extract"))
        if not extract:
            continue
        title = _clean(page.get("title"))
        results.append(
            {
                "title": title,
                "url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                "snippet": extract,
                "source": "Wikipedia",
            }
        )
    return results


def _weather_city(query: str) -> str:
    patterns = (
        r"(?:weather|temperature|forecast)\s+(?:in|for|at|of)\s+([A-Za-z][A-Za-z\s.-]{1,40})",
        r"([A-Za-z][A-Za-z\s.-]{1,40})\s+ka\s+(?:mausam|mosam|temperature)",
        r"(?:mausam|mosam)\s+([A-Za-z][A-Za-z\s.-]{1,40})\s+ka",
        r"([A-Za-z][A-Za-z\s.-]{1,40})\s+weather",
    )
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            city = re.sub(
                r"\b(aaj|kal|today|now|kaisa|kaisi|kya|hai|hain|mein|me|ka|ki|ke|please|batao|bataiye)\b|[?.!]",
                "",
                match.group(1),
                flags=re.IGNORECASE,
            ).strip(" ,.-")
            if city:
                return city
    return ""


def _weather_results(query: str, limit: int = 1) -> list[dict[str, str]]:
    """Free live weather via Open-Meteo (no API key)."""
    if not WEATHER_TRIGGER.search(query):
        return []
    city = _weather_city(query)
    if not city:
        return []

    geo = _request_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": city, "count": 1, "language": "en", "format": "json"},
    )
    places = geo.get("results") or []
    if not places:
        return []
    place = places[0]
    forecast = _request_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
            "timezone": "auto",
        },
    )
    current = forecast.get("current") or {}
    if "temperature_2m" not in current:
        return []
    condition = WMO_CONDITIONS.get(current.get("weather_code"), "Unknown conditions")
    place_name = f"{place['name']}, {place.get('country', '')}".strip(", ")
    snippet = (
        f"Live weather in {place_name} at {current.get('time', 'now')}: "
        f"{current['temperature_2m']}°C, {condition}, "
        f"humidity {current.get('relative_humidity_2m', '?')}%, "
        f"wind {current.get('wind_speed_10m', '?')} km/h."
    )
    return [
        {
            "title": f"Weather in {place_name}",
            "url": "https://open-meteo.com/",
            "snippet": snippet,
            "source": "Open-Meteo",
        }
    ][:limit]


def needs_web_search(message: str) -> bool:
    """Decide whether a prompt is likely to need fresh/external information."""
    text = message.strip()
    if not text:
        return False
    if text.startswith("/search"):
        return True
    return bool(WEB_TRIGGER.search(text))


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Collect and deduplicate free web results for ``query``."""
    clean_query = re.sub(r"^/search\s*", "", query.strip()).strip()
    if not clean_query:
        return []

    tokens = _query_tokens(clean_query)
    providers = (_weather_results, _duckduckgo_results, _bing_results)
    results: list[dict[str, str]] = []

    # Query the free providers in parallel so search stays fast.
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(provider, clean_query, max_results) for provider in providers]
        for future in futures:
            try:
                results.extend(future.result())
            except (requests.RequestException, ValueError, KeyError, TypeError):
                continue

    # Wikipedia is a stable free fallback when the other sources are thin.
    if len(results) < 2:
        try:
            results.extend(_wikipedia_results(clean_query, max_results))
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for item in results:
        key = item["url"].rstrip("/").lower() or item["title"].lower()
        snippet = item["snippet"]
        if not snippet or len(snippet) < 20 or key in seen:
            continue
        if tokens and _relevance(item, tokens) == 0:
            continue
        seen.add(key)
        unique.append(
            {
                "title": item["title"][:140],
                "url": item["url"][:300],
                "snippet": snippet[:600],
                "source": item["source"],
            }
        )
        if len(unique) >= max_results:
            break

    unique.sort(key=lambda item: _relevance(item, tokens), reverse=True)
    return unique[:max_results]


def build_web_context(results: list[dict[str, str]], max_chars: int = 1400) -> str:
    """Compact context block that fits small local models (2048-token window)."""
    lines: list[str] = []
    used = 0
    for index, item in enumerate(results, start=1):
        snippet = item["snippet"]
        entry = f"[{index}] {item['title']} ({item['source']}): {snippet} | {item['url']}"
        if used + len(entry) > max_chars:
            remaining = max_chars - used
            if remaining > 120:
                lines.append(entry[:remaining].rstrip() + "...")
            break
        lines.append(entry)
        used += len(entry)
    return "\n".join(lines)
