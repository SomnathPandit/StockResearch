from typing import Optional
from pydantic import BaseModel, Field

class Company(BaseModel):
    name: str = Field(description="The name of the company")
    ticker: str = Field(description="The stock ticker of the company")
    price: float = Field(description="The current share price of the company")

class CompanyDetails(BaseModel):
    ticker: str = Field(description="The stock ticker of the company")
    profile: str = Field(description="profile of the company")
    company_ratios: str = Field(description="various important ratios of the company in json format")
    analysis: str = Field(description="pros-cons analysis of the company")
    peer_comparison: str = Field(description="peer comparison in same/similar industry")
    quarters: str = Field(description="quarterly result of the company")
    profie_loss: str = Field(description="yearly sales, expenses, operating profit, net profit and other information")
    balance_sheet: str = Field(description="Yearly assets and liabilities information")
    cash_flow: str = Field(description="Yearly cashflow activities")
    roce_ratios: str = Field(description="Days payable, working capital days, yearly ROCE")
    shareholding_pattern: str = Field(description="shareholding patterns of FIIs, DIIs, Promoters, Government and Public")
    documents: Optional[str] | list[dict] = Field(default=None, description="Link of various documents like recent and important annoucements, annual reports, credit ratings etc")

class ResearchReport(BaseModel):
    name: str = Field(description="The name of the company")
    ticker: str = Field(description="The stock ticker of the company")
    report: str = Field(description="Research report and recommendation about the company's stock analysis")

