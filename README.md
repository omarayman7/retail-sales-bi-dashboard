# Executive Retail BI Dashboard

An interactive business-intelligence dashboard built with **Streamlit** and **Plotly**,
using `data/retail_sales_cleaned.csv` (1,000 retail transactions, 1 Jan 2023 to 1 Jan 2024).

## What the dashboard contains

- 5 KPI cards: total revenue, transactions, average order value, units sold, best month
- 4 charts: monthly trend (with a by-category toggle), revenue by category, revenue by age group and gender, month x category heatmap
- 5 sidebar filters: date range, product category, gender, age group, exact age range (plus a Reset button)
- 7 automated business insights that rewrite themselves when the filters change
- A drill-down table (pick a month and a category) and a CSV download of the filtered data
- A clear message when the filters return no data

### About the incomplete month (Jan 2024)

The dataset ends on 1 Jan 2024, so that month holds only 2 transactions. A month counts as
"incomplete" when the data, or the selected date range, does not cover every day of it.
Incomplete months stay in all totals and charts, but are drawn dashed with a hollow marker
and are excluded from month-over-month growth.

## Project structure

```
retail_dashboard/                  <- this folder becomes the root of the GitHub repository
├── app.py                         # The dashboard page. This is the main app file.
├── config.py                      # Paths, colours and fixed settings
├── data_utils.py                  # Loading, filtering, monthly and KPI calculations (pandas only)
├── insights.py                    # Rules that write the automated insights
├── charts.py                      # The four Plotly charts
├── ui.py                          # Header, KPI strip, insight cards and page styling
├── requirements.txt               # Python libraries to install
├── README.md                      # This file
├── .gitignore                     # Files Git must not track
├── .streamlit/
│   └── config.toml                # Theme (light mode and colours)
└── data/
    └── retail_sales_cleaned.csv   # Cleaned dataset (read-only: the app never writes to it)
```

The data file is found through a path relative to `config.py`, so the app runs from any
location as long as the `data/` folder stays next to `app.py`.

## Run it locally

Requires Python 3.10 or newer. Open a terminal **inside the project folder** (the one containing `app.py`).

**Windows**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks the activation script, use Command Prompt (cmd) instead, or run
`Set-ExecutionPolicy -Scope Process RemoteSigned` first.

**Mac / Linux**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Your browser opens at http://localhost:8501. Stop the app with Ctrl+C in the terminal.

## Put the project on GitHub

You need a free GitHub account and Git installed (check with `git --version`).

**1. Create an empty repository on GitHub**
Sign in at github.com, click **New repository**, and choose a name such as `retail-bi-dashboard`.
Set it to **Public**. Do **not** tick "Add a README", ".gitignore" or "license": this project already has its own.

**2. Open a terminal in the project folder**
It must be the folder that contains `app.py`. `app.py` has to sit at the top level of the repository,
and the `.streamlit` and `data` folders next to it.

**3. Start the repository**

```
git init -b main
git status
```

Check the `git status` list: you should see `data/retail_sales_cleaned.csv`, `app.py`, `.gitignore` and the other
project files, and you should NOT see `venv/` or `__pycache__/`.

**4. Make the commits** (one possible sequence, using Conventional Commits)

```
git add .gitignore requirements.txt
git commit -m "chore: add gitignore and requirements"

git add data/retail_sales_cleaned.csv
git commit -m "feat(data): add cleaned retail sales dataset"

git add config.py
git commit -m "feat(config): add paths, colour palette and settings"

git add data_utils.py
git commit -m "feat(data): add loading, filtering and monthly summary logic"

git add insights.py
git commit -m "feat(insights): add rule-based automated business insights"

git add charts.py
git commit -m "feat(charts): add trend, category, age-gender and heatmap charts"

git add ui.py .streamlit/config.toml
git commit -m "feat(ui): add executive theme, header and KPI strip"

git add app.py
git commit -m "feat(app): assemble dashboard with filters, drill-down and CSV export"

git add README.md
git commit -m "docs: add README with setup and deployment instructions"
```

**5. Connect to GitHub and push** (replace `YOUR-USERNAME` and the repository name)

```
git remote add origin https://github.com/YOUR-USERNAME/retail-bi-dashboard.git
git push -u origin main
```

GitHub no longer accepts your account password for pushing. When asked to sign in, use the browser
sign-in window that Git offers, or install GitHub Desktop / the GitHub CLI (`gh auth login`),
or use a personal access token in place of the password.

**6. Check the result**
Refresh your repository page on github.com. You should see `app.py`, `requirements.txt`, `.streamlit/config.toml`
and the `data` folder containing `retail_sales_cleaned.csv`. If `data/` is missing, the deployed app cannot start.

## Deploy on Streamlit Community Cloud (free)

1. Go to https://share.streamlit.io and sign in with your GitHub account. Allow access to your repositories when asked.
2. In your workspace, click **Create app** (top right) and choose to deploy an app from a GitHub repository.
3. Fill in the form:
   - **Repository:** `YOUR-USERNAME/retail-bi-dashboard`
   - **Branch:** `main`
   - **Main file path:** `app.py`  (this is the file that starts the dashboard)

   If the suggestions list does not show your repository, type the details in manually.
4. Optional: in the **App URL** field, pick a memorable subdomain such as `retail-bi-dashboard-yourname`.
   If you leave it blank, a URL is generated from your GitHub name, repository name, file name and a random code.
5. Optional: open **Advanced settings**. Python 3.12 is the default and works for this project. No secrets are needed.
6. Click **Deploy**. The first build takes a few minutes and shows its logs on the right-hand side.
   Dependencies are installed automatically from `requirements.txt`.

### How to get the public URL

When the build finishes, the dashboard opens in your browser. Its web address is your public URL, and it
ends in `.streamlit.app`. Copy it from the browser address bar, or find the app in your Streamlit workspace
and use its link. If you chose a custom subdomain it looks like `https://your-subdomain.streamlit.app`.
You can change the subdomain later in the app's settings.

Before submitting the link, open it in a private/incognito browser window to confirm it loads without
signing in. If it asks you to sign in, open the app's sharing settings and make it viewable by anyone with the link.

### Updating the deployed app

Commit your change and run `git push`. Community Cloud picks up changes from the `main` branch automatically.

### If something goes wrong

- **`ModuleNotFoundError`:** a library is missing from `requirements.txt`.
- **"Could not find the data file":** the `data/` folder was not pushed. Check that `data/retail_sales_cleaned.csv` is visible on GitHub.
- **App cannot find `app.py`:** the main file path is wrong, or the project sits inside an extra folder in the repository. `app.py` must be at the top level.
