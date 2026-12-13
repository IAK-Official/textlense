TEXTLENS: AI TEXT ANALYTICS STUDIO
==================================

Course:       Tools and Techniques for Data Science (MSCS, ITU, Fall 2026)
Project type: Term project, Option 2: AI-Based Data Science Tool
Student:      Ishtiaq Ahmad (MSCS26014)

Live link:    https://textlense.duckdns.org
Git repo:     https://github.com/IAK-Official/textlense  (public, branch "main")
Demo video:   TextLens Tutorial.mp4 (submitted separately, not in the Git repo)


1. WHAT IT DOES
---------------
TextLens analyses large sets of comments, such as reviews, survey answers,
support tickets or tweets. The user uploads a CSV or Excel file and gets a
dashboard with:

  - Sentiment:   positive, neutral or negative, for every comment
  - Topics:      3 to 10 groups of similar comments, found without labels
  - Red flags:   exact copies, near-copies, abusive language, and days with
                 an unusual burst of copied comments, each with a reason
  - Trends:      comment count, negative share and topics over time
  - Comparison:  low against high ratings, or two categories
  - AI summary:  a short plain-English summary with suggested actions
  - Explorer:    search and filter the individual comments
  - Downloads:   the data with the new columns (CSV) and a report (HTML)

A separate page, "How accurate is it?", shows the measured model accuracy.


2. HOW TO USE IT
----------------
  1. Open the website (live link above, or http://localhost:3000 locally).
  2. Upload a .csv or .xlsx file (up to 20 MB), or choose a built-in sample.
  3. Check the suggested text, date and rating columns. Date and rating are
     optional: trends need a date, and the comparison needs a rating or
     category column.
  4. Click "Analyse" to open the dashboard.

For a quick test, choose the "Made-up shop feedback" sample. It contains
planted copies, abusive comments and a burst, so every red flag appears.


3. HOW TO RUN IT LOCALLY (WINDOWS)
----------------------------------
Needed: Python 3.12 or newer, Node.js 20.9 or newer, and Git.

Download the code:
    git clone https://github.com/IAK-Official/textlense.git textlens
    cd textlens

PowerShell window 1, backend (start in the textlens folder):
    cd backend
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe -m uvicorn main:app --port 8000

PowerShell window 2, website (start in the textlens folder):
    cd frontend
    npm install
    npm run dev

Then open http://localhost:3000

After this first setup, "Start TextLens.bat" starts both parts and opens the
browser. It works inside the "textlens" folder and next to it.

Optional AI key: copy .env.example to .env in the textlens folder, add a
Google AI Studio key after GEMINI_API_KEY= and restart the backend. Without a
key everything still works: topic names and the summary are then built from
keywords and numbers.


4. TECHNOLOGY
-------------
  Website:     Next.js 16, React 19, Tailwind CSS 4, Recharts
  Backend:     Python, FastAPI, Uvicorn
  Data and ML: pandas, NumPy, SciPy, scikit-learn, VADER
  AI:          Google Gemini (default model: gemini-3.5-flash-lite)
  Tests:       pytest
  Deployment:  scripts for Ubuntu on AWS Lightsail, with Nginx and systemd


5. METHODS
----------
  Cleaning:        removes links, @mentions and unusable comments
  Sentiment:       VADER score from -1 to +1; positive from 0.05, negative
                   from -0.05 down, neutral in between
  Topics:          TF-IDF and K-means; the silhouette score selects the
                   number of topics
  Near-copies:     cosine similarity of TF-IDF vectors, 90% or higher
  Abusive language: TF-IDF and logistic regression, trained on 40,000
                   Wikipedia comments, plus a small word list
  Bursts:          days more than 3 standard deviations above the average,
                   with at least 10 comments and 30% of them copied
  Names, summary:  Gemini, with built-in texts as a fallback

All limits and thresholds are in textlens/backend/config.py.


6. RESULTS
----------
Sentiment, on 2,854 hand-labelled airline tweets:

  Method                                  Accuracy   Macro F1
  VADER (used in the app)                 54.6%      50.9%
  Own model, trained on airline tweets    79.5%      74.7%
  Always guessing "negative"              63.6%      -

VADER scores below simple guessing here, because most of these tweets are
complaints and polite words mislead it. The app still uses it because it works
on any subject, while the trained model has only learned airline tweets.

Abusive language, on 10,000 unseen Wikipedia comments (ROC-AUC 0.968):

  Flag when the score is at least         Precision  Recall   F1
  80% (used in the app)                   89.5%      54.2%    67.5%
  50%                                     65.7%      82.6%    73.1%

The app uses 80% because wrongly accusing a normal comment is worse than
missing an abusive one.

Automated tests: 30 of 30 passed on 13 December 2026 (Python 3.14).
To run them, in textlens/backend:  .venv\Scripts\python.exe -m pytest


7. PROJECT STRUCTURE
--------------------
  textlens/                the code (this folder is the Git repo)
    README.txt             this file
    Start TextLens.bat     starts the app on Windows
    README.md              technical guide
    .env.example           template for the AI key
    backend/               Python API and analysis
      main.py              web API routes
      analysis.py          runs all steps in order
      loading.py, cleaning.py, sentiment.py, topics.py
      flags.py, trends.py, ai.py, report.py, storage.py
      config.py            limits and thresholds
      models/              trained model and accuracy figures
      samples/             built-in sample files
      training/            training and evaluation scripts
      tests/               automated tests
    frontend/              website (pages in app/, parts in components/)
    deploy/                server setup scripts and guide

Deployment steps are in textlens/deploy/README.md.


8. DATA SOURCES
---------------
Built-in samples:
  Amazon reviews       Datafiniti, Kaggle       CC BY-NC-SA 4.0
    https://www.kaggle.com/datasets/datafiniti/consumer-reviews-of-amazon-products
  Airline tweets       Crowdflower, Kaggle      CC BY-NC-SA 4.0
    https://www.kaggle.com/datasets/crowdflower/twitter-airline-sentiment
  Support tickets      suraj520, Kaggle         CC0 (synthetic data)
    https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset
  Made-up demo         written for this project

Training data for the abusive-language model:
  Jigsaw Toxic Comment Classification Challenge, Kaggle
    https://www.kaggle.com/competitions/jigsaw-toxic-comment-classification-challenge

The Amazon and airline data may only be used for non-commercial purposes.
The raw training files are not in the Git repo because of their size.


9. PRIVACY
----------
  - Uploads and results are temporary files. The running app deletes them
    after 24 hours.
  - Gemini receives totals, keywords and at most 10 short sample comments per
    analysis, with emails and long numbers hidden. It never gets the full file.
  - On the free Gemini tier, Google may use this data to improve its products,
    so confidential comments should not be analysed with a free key.


10. LIMITATIONS
---------------
  - Sarcasm, Roman Urdu and mixed languages are harder to score.
  - The abusive-language model learned from Wikipedia comments. It can flag
    harsh but fair criticism, and it scores some harmless sentences that
    mention identity too high.
  - At most 20,000 rows are analysed; larger files are randomly sampled.
  - Topics, red flags and comparisons need at least 50 usable comments.
  - Topics are groups of similar words, and some overlap.
  - Red flags are risk signals, not proof.
