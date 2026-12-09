import os
import re
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.cinafilm.com/movies/catch-me-if-you-can-2002/reviews/"
CRITIC_URL = "https://www.cinafilm.com/movies/catch-me-if-you-can-2002/critic-reviews/"
USER_URL = "https://www.cinafilm.com/movies/catch-me-if-you-can-2002/user-reviews/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
OUTPUT_FILE = "cinafilm_catch_me_if_you_can_2002_reviews.csv"


def get_total_pages(soup):
    """Extract the highest page number from Cinafilm pagination."""
    pag = soup.select_one("div.pagination")
    if not pag:
        return 1
    nums = [int(m) for m in re.findall(r"\b(\d+)\b", pag.get_text(" ", strip=True))]
    return max(nums) if nums else 1


def get_with_retry(session, url, retries=4, timeout=30):
    """Fetch URL with retries and backoff for transient network timeouts."""
    for attempt in range(retries):
        try:
            resp = session.get(url, headers=HEADERS, timeout=timeout)
            if resp.status_code == 200:
                return resp
            time.sleep(1.5 * (attempt + 1))
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts")


def scrape_page(url, reviewer_type, session=None):
    """Scrape all review cards from a single Cinafilm Critic or User listing page."""
    sess = session or requests
    resp = get_with_retry(sess, url, retries=4, timeout=30)
    soup = BeautifulSoup(resp.text, "html.parser")
    cards = soup.select("[itemprop='review']")

    rows = []
    for card in cards:
        link_el = card.select_one("h3 a")
        href = link_el["href"] if link_el and link_el.has_attr("href") else ""
        full_link = (
            "https://www.cinafilm.com" + href
            if href.startswith("/")
            else href
        )
        # Strict scope guard: only Catch Me If You Can (2002) reviews
        if "/movies/catch-me-if-you-can-2002/reviews/" not in full_link:
            continue

        id_match = re.search(r"/reviews/(\d+)-", full_link)
        review_id = id_match.group(1) if id_match else full_link.rstrip("/").split("/")[-1]

        author_el = card.select_one("[itemprop='author'] [itemprop='name']")
        reviewer_name = author_el.get_text(strip=True) if author_el else "Unknown"

        pub_el = card.select_one("[itemprop='publisher'] [itemprop='name']")
        if reviewer_type == "Critic":
            review_source = pub_el.get_text(strip=True) if pub_el else "Independent Critic"
        else:
            review_source = "Audience"

        rating_el = card.select_one("[itemprop='reviewRating'] meta[itemprop='ratingValue']")
        star_rating = float(rating_el["content"]) if rating_el and rating_el.has_attr("content") else None

        date_el = card.select_one("meta[itemprop='datePublished']")
        review_date = date_el["content"] if date_el and date_el.has_attr("content") else None

        snippet = link_el.get_text(" ", strip=True) if link_el else ""

        rows.append({
            "review_id": str(review_id),
            "reviewer_type": reviewer_type,
            "reviewer_name": reviewer_name,
            "review_source": review_source,
            "star_rating": star_rating,
            "review_date": review_date,
            "review_url": full_link,
            "text": snippet,
        })
    return rows, soup


def fetch_full_review_body(row):
    """Fetch full review text from [itemprop='reviewBody'] on the individual review page."""
    url = row["review_url"]
    if not url:
        return row["review_id"], row["text"]

    for attempt in range(4):
        try:
            time.sleep(random.uniform(0.15, 0.35))
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                body = soup.select_one("[itemprop='reviewBody']")
                if body:
                    full_text = body.get_text(" ", strip=True)
                    if full_text:
                        return row["review_id"], full_text
                return row["review_id"], row["text"]
            time.sleep(1.5 * (attempt + 1))
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return row["review_id"], row["text"]


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    # Quick check on base URL
    base_resp = session.get(BASE_URL, timeout=20)
    print(f"Base URL status: {base_resp}")

    all_rows = []
    for reviewer_type, tab_url in [("Critic", CRITIC_URL), ("User", USER_URL)]:
        first_rows, first_soup = scrape_page(tab_url, reviewer_type, session=session)
        total_pages = get_total_pages(first_soup)
        print(f"{reviewer_type}: page 1 -> {len(first_rows)} reviews | total pages: {total_pages}")
        all_rows.extend(first_rows)

        for page in range(2, total_pages + 1):
            time.sleep(random.uniform(1.0, 2.0))
            page_url = f"{tab_url}?page={page}"
            page_rows, _ = scrape_page(page_url, reviewer_type, session=session)
            all_rows.extend(page_rows)
            if page % 5 == 0 or page == total_pages:
                print(f"[{reviewer_type}] pages done: {page}/{total_pages} | reviews so far: {len(all_rows)}")

    print(f"\nFetching full [itemprop='reviewBody'] text for {len(all_rows)} reviews...")
    body_map = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(fetch_full_review_body, r) for r in all_rows]
        done_count = 0
        for fut in as_completed(futures):
            rid, txt = fut.result()
            body_map[rid] = txt
            done_count += 1
            if done_count % 100 == 0 or done_count == len(all_rows):
                print(f"Full bodies fetched: {done_count}/{len(all_rows)}")

    for r in all_rows:
        r["text"] = body_map.get(r["review_id"], r["text"])

    df = pd.DataFrame(all_rows)
    df = df[["review_id", "reviewer_type", "reviewer_name", "review_source", "star_rating", "review_date", "text"]]
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")
    print(f"\nSaved {OUTPUT_FILE}: shape={df.shape}")
    print(df["reviewer_type"].value_counts())


if __name__ == "__main__":
    main()
