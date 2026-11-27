from langchain_community.utilities import GoogleSerperAPIWrapper
import pandas
import yfinance as yf
import csv
import os
import requests
import re

from pathlib import Path
from sys import exception
from langchain_core.tools import Tool, tool
from playwright.sync_api import sync_playwright
import configs
from models import Company, CompanyDetails
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from rag.retriever import retrieve_company_evidence


@tool
def getdatetime_now() -> str:
    """Get the current date and time in the format YYYYMMDD-HHMMSS"""
    return datetime.now().strftime("%Y%m%d-%H%M%S")

@tool
def get_share_price(ticker: str) -> Company:
    """Get the current share price of a given stock ticker"""
    stock = yf.Ticker(ticker + ".NS")
    name = stock.info.get('longName', 'N/A')
    price = stock.history(period="1d")['Close'].iloc[0]

    return Company(
        ticker= ticker,
        name=name,
        price=round(price, 2)
    )

@tool
def get_price_history(ticker: str, period: str = "1y") -> pandas.DataFrame:
    """Get historical daily stock price and volume data over a specific period (e.g., 1mo, 1y)."""
    stock = yf.Ticker(ticker + ".NS")
    hist = stock.history(period=period)
    return hist [["Close", "Volume"]]

@tool
def get_company_information(ticker: str) -> CompanyDetails:
    """Get various stock related informations about a company from screener.in website for a given stock ticker"""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            # Open login page
            page.goto("https://www.screener.in/login/")
            # Fill login form
            page.get_by_label("Email").fill(configs.EMAIL)
            page.get_by_label("Password").fill(configs.PASSWORD)
            # Click Login
            page.get_by_role("button", name="Log in").click()
            page.wait_for_load_state("domcontentloaded")
            print("Login is successfull.")

            url = f"https://www.screener.in/company/{ticker}/consolidated/"

            # Navigate to the page you want to scrape
            page.goto(url, wait_until="domcontentloaded")            
            page.locator("body").wait_for()
            # Wait for 10 seconds
            page.wait_for_timeout(5000)
            print("Company page loaded successfully")

            # Get text
            company_profile = page.locator("div.company-profile").inner_html()
            company_ratios = str(extract_company_ratios(page.locator("div.company-ratios").inner_html()))
            peers_comparison = html_table_to_markdown(page.locator("section#peers table"))
            quarters = html_table_to_markdown(page.locator("section#quarters table"))
            profit_loss = html_table_to_markdown(page.locator("section#profit-loss table"))
            balance_sheet = html_table_to_markdown(page.locator("section#balance-sheet table"))
            cash_flow = html_table_to_markdown(page.locator("section#cash-flow"))
            roce_ratios = html_table_to_markdown(page.locator("section#ratios"))
            shareholding = html_table_to_markdown(page.locator("section#shareholding"))
            documents = extract_annual_report_links(page.locator("section#documents").inner_html())
            analysis = page.locator("section#analysis").inner_html()

            company_details = CompanyDetails(
                ticker=ticker,
                profile=company_profile,
                company_ratios =company_ratios,
                analysis=analysis,
                peer_comparison=peers_comparison,
                quarters=quarters,
                profie_loss=profit_loss,
                balance_sheet=balance_sheet,
                cash_flow=cash_flow,
                roce_ratios=roce_ratios,
                shareholding_pattern=shareholding,
                documents=documents
            )


            #print("Company details:")
            #print(company_details)
            #print("Company details retrieved successfully")

            return company_details

    except Exception as e:
        print(f"Error while retrieving {ticker}: {e}")
        raise


def extract_company_ratios(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    ratios = {}

    for item in soup.select("#top-ratios > li"):
        name_tag = item.select_one(".name")
        value_tag = item.select_one(".value")

        if not name_tag or not value_tag:
            continue

        name = name_tag.get_text(" ", strip=True)
        value = value_tag.get_text(" ", strip=True)

        ratios[name] = value
        
    return ratios


def extract_annual_report_links(html_content: str) -> list[dict]:

    soup = BeautifulSoup(html_content, "html.parser")
    # Locate annual reports section
    annual_reports = soup.select_one(
        "div.documents.annual-reports"
    )

    if not annual_reports:
        return []

    reports = []

    for link in annual_reports.select("ul.list-links li a[href]"):

        title = link.get_text(strip=True)
        url = urljoin("https://www.screener.in", link["href"])

        # Extract year from report title
        year_match = re.search(r"\b(20\d{2})\b", title)

        if year_match:
            reports.append({
                "title": title,
                "year": int(year_match.group(1)),
                "url": url
            })

    return sorted(
        reports,
        key=lambda x: x["year"],
        reverse=True
    )


def validate_company_details(details: CompanyDetails):
    if not details.profile:
        print(f"Company profile not found for: {details.ticker}")
    if not details.company_ratios:
        print(f"Company company ratios not found for: {details.company_ratios}")
    if not details.balance_sheet:
        print(f"Company balance sheet not found for: {details.balance_sheet}")
    if not details.analysis:
        print(f"Company analysis not found for: {details.analysis}")
    if not details.cash_flow:
        print(f"Company cash flow not found for: {details.cash_flow}")
    if not details.documents:
        print(f"Company documents not found for: {details.documents}")
    if not details.quarters:
        print(f"Company quarters result not found for: {details.quarters}")
    if not details.peer_comparison:
        print(f"Company peer comparison not found for: {details.peer_comparison}")
    if not details.profie_loss:
        print(f"Company profit loss not found for: {details.profie_loss}")
    if not details.shareholding_pattern:
        print(f"Company shareholding pattern not found for: {details.shareholding_pattern}")


def html_table_to_markdown(table):
    rows = table.locator("tr")

    data = []

    for i in range(rows.count()):
        cells = rows.nth(i).locator("th, td")

        row = []
        for j in range(cells.count()):
            text = cells.nth(j).inner_text().strip()
            text = " ".join(text.split())  # clean whitespace
            row.append(text)

        data.append(row)

    if not data:
        return ""

    # First row = header
    headers = data[0]

    # Markdown header
    markdown = "| " + " | ".join(headers) + " |\n"
    markdown += "|" + "|".join("---" for _ in headers) + "|\n"

    # Data rows
    for row in data[1:]:
        markdown += "| " + " | ".join(row) + " |\n"

    return markdown



@tool
def load_portfolio(file_path: str) -> list[dict]:
    """Provides current portfolio in list of typed dictionaries format. These columns are in INR currency - Avg. cost, LTP, Cur. val"""

    portfolio = []
    with open(file_path, mode="r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "Instrument", "Qty", "Avg. cost", "LTP", "Invested", "Cur. val"
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                f"CSV must contain columns: {required_columns}"
            )

        for row in reader:
            stock = {
                "instrument": row["Instrument"].strip(),
                "quantity": int(row["Qty"]),
                "average_cost": float(row["Avg. cost"]),
                "ltp": float(row["LTP"]),
                "invested": float(row["Invested"]),
                "current_value": float(row["Cur. val"]),
            }

            stock["profit_loss"] = round(
                stock["current_value"] - stock["invested"], 2
            )

            stock["profit_loss_pct"] = (
                round(stock["profit_loss"] / stock["invested"] * 100, 2)
                if stock["invested"] else 0.0
            )

            portfolio.append(stock)

    return portfolio

# g_search = GoogleSerperAPIWrapper()
# search_tool = Tool(
#     name="google_serper_search",
#     func=g_search.run,
#     description="""Useful for when you need to answer questions about current events or look up real-time information on Google.
#         In query site url should not be enclosed with double quotes, e.g. dont pass query '"pfcindia.com" annual-reports' instead pass query 'site:pfcindia.com annual-reports',
#         """
# )

@tool
def google_search_tool(query: str) -> str:
    """Useful for when you need to answer questions about current events or look up real-time information on Google."""

    try:
        search = GoogleSerperAPIWrapper(
            serper_api_key=os.environ["SERPER_API_KEY"],
            gl="in",
            hl="en",
            k=10,
        )

        results = search.results(query)

        if not results:
            return (
                "SEARCH_STATUS: SUCCESS_NO_RESULTS\n"
                "No results were returned. This does not prove that "
                "the requested information does not exist."
            )

        return f"SEARCH_STATUS: SUCCESS\nResults:\n{results}"

    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None

        if status == 400:
            return (
                "SEARCH_STATUS: ERROR\n"
                "The search request was rejected with HTTP 400 (Bad Request). "
                "Check the query, request parameters, and Serper API request format. "
                "Do not treat this as a successful search or assume no results exist. "
                "Do not retry the identical request without correcting it.\n"
                "In query site url should not be enclosed with double quotes, e.g. dont query '\"pfcindia.com\" annual-reports' instead pass query 'pfcindia.com annual-reports'"
            )

        if status in (401, 403):
            return (
                "SEARCH_STATUS: ERROR\n"
                "Serper authentication or permission failed. "
                "Check the API key and account access. Do not retry unchanged."
            )

        if status == 429 or (status is not None and status >= 500):
            return (
                f"SEARCH_STATUS: TEMPORARY_ERROR\n"
                f"Serper returned HTTP {status}. Retry later with a limited "
                "number of attempts; if it continues failing, continue without "
                "web search and disclose the limitation."
            )

        return (
            f"SEARCH_STATUS: ERROR\n"
            f"Serper request failed with HTTP {status}. "
            "Continue only if the missing search data is not essential."
        )

    except requests.RequestException:
        return (
            "SEARCH_STATUS: TEMPORARY_ERROR\n"
            "A network error prevented the web search. Retry a limited number "
            "of times; do not fabricate search results."
        )

    except Exception:
        return (
            "SEARCH_STATUS: ERROR\n"
            "An unexpected internal error occurred during web search. "
            "Do not treat the search as successful."
        )



@tool
def search_company_documents(
    ticker: str,
    query: str
) -> list:
    """
    Search the company's annual reports, investor
    presentations and other indexed documents.

    Use this tool to retrieve evidence for management
    quality and corporate governance research.
    """

    return retrieve_company_evidence(
        ticker=ticker,
        query=query,
        k=5
    )