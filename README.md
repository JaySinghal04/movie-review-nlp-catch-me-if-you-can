# Social Media Analytics Project: Critic vs. User Reviews on *Catch Me If You Can (2002)*

**Author:** Jay Singhal (Roll No: MBA25125)  
**Data Source:** [Cinafilm — Catch Me If You Can (2002) Reviews](https://www.cinafilm.com/movies/catch-me-if-you-can-2002/reviews/)

---

## Project Brief

This project compares how professional film critics and general audience users evaluate Steven Spielberg's *Catch Me If You Can (2002)*. All available Critic and User reviews for the film were scraped from Cinafilm using `requests` and `BeautifulSoup`, cleaned separately by segment, and analyzed across vocabulary, named entities, sentiment polarity, supervised classification, and topic modelling.

---

## Dataset Breakdown (*Catch Me If You Can*, 2002)

| Segment | Scraped Rows | Cleaned & Deduplicated Rows | Mean Score (0–10) | Median Score | Rating Split (`Positive >= 8`, `Neutral 6–7`, `Negative <= 5`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Critic** | 123 (7 pages) | **123** | **8.10** (SD = 1.38) | 8.0 | 95 Positive / 23 Neutral / 5 Negative |
| **User (Audience)** | 784 (40 pages) | **569** | **8.69** (SD = 1.40) | 8.0 | 512 Positive / 51 Neutral / 6 Negative |
| **Total** | **907** | **692** | — | — | **607 Positive / 74 Neutral / 11 Negative** |

---

## Methodology Snapshot

1. **Web Scraping (`scraper.py`):** Paginated `/critic-reviews/` and `/user-reviews/` strictly under `/movies/catch-me-if-you-can-2002/` and fetched full `[itemprop="reviewBody"]` text for each review card.
2. **Data Cleaning & EDA:** Normalized scores, removed URLs/whitespace noise, filtered `< 3` words, dropped duplicates per `(reviewer_type, clean_text)`, and ran Mann–Whitney U and Welch's t-tests on Critic vs. User ratings.
3. **Text Preprocessing & TF-IDF:** Lowercasing, punctuation/number removal, tokenization, domain stopword filtering, Porter stemming, WordNet lemmatization, and unigram/bigram `TfidfVectorizer`.
4. **POS Tagging & NER (`spaCy en_core_web_sm`):** Extracted top Nouns, Adjectives, Adjective–Noun pairs, and normalized Named Entities (`Steven Spielberg`, `Leonardo DiCaprio`, `Tom Hanks`, `Frank Abagnale Jr.`, `FBI`, `Pan Am`).
5. **Sentiment Analysis:**
   - *Lexicon-Based:* VADER (`SentimentIntensityAnalyzer`) and TextBlob polarity & subjectivity, plus 6 concrete model-disagreement case studies.
   - *Machine Learning:* Separate `TfidfVectorizer` + balanced `LogisticRegression` models trained on ground-truth rating tiers.
6. **Topic Modelling:** Dataset diagnostics and 5-topic MALLET runs (`little_mallet_wrapper`, with automatic `os.chmod` binary permission handling on Linux/Colab and a `tomotopy.DMRModel` fallback when Java is absent), plus separate 5-topic `tomotopy.LDAModel` runs for Critics and Users with bolded representative excerpts and z-score rating heatmaps.

---

## Key Findings

| Dimension | Critic Reviews (`n = 123`) | User Reviews (`n = 569`) |
| :--- | :--- | :--- |
| **Rating Level** | Significantly lower (`mean = 8.10/10`, Mann–Whitney `p = 0.000005`) | Significantly higher (`mean = 8.69/10`) |
| **VADER & TextBlob** | Mean VADER = `0.503`; Subjectivity = `0.495` | Mean VADER = `0.647`; Subjectivity = `0.589` |
| **Sentiment Model Accuracy** | VADER `62.6%` / TextBlob `63.4%` / ML `68.0%` | VADER `80.7%` / TextBlob `82.1%` / ML `90.4%` |
| **Dominant Focus** | Direction, breezy tone, period craft, runtime pacing | DiCaprio–Hanks chemistry, Frank Abagnale true story, fun |

---

## Repository Files

- `SMA_Final_Project.ipynb` — Complete executed notebook with inline charts, tables, and bolded topic excerpts.
- `scraper.py` — Standalone Cinafilm scraper (`requests` + `BeautifulSoup`).
- `cinafilm_catch_me_if_you_can_2002_reviews.csv` — Raw scraped dataset (907 reviews).
- `Topic-Distributions.csv` — Document-level 5-topic distributions exported from Section 8 (692 cleaned reviews).
- `requirements.txt` — Python package dependencies.
- `.gitignore` — Excludes virtual environments, cache folders, and local MALLET binaries.

---

## Reproduction Steps

```bash
# 1. Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 2. (Optional) Re-run the standalone scraper
python scraper.py

# 3. Execute the notebook in-place
jupyter nbconvert --to notebook --execute --inplace SMA_Final_Project.ipynb
```
