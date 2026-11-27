# evaluation/datasets.py

from dotenv import load_dotenv
from langsmith import Client
import configs

load_dotenv(override=True)

DATASETS = {
    "stock_filter": "stock-filter-eval-v1",
    "management_research": "management-research-eval-v1",
    "report_writer": "report-writer-eval-v1",
}

CASES = {
    "stock_filter": [
        {
            "inputs": {
                "companies": [
                    {
                        "ticker": "AAA",
                        "roe": 18.0,
                        "debt_to_equity": 2.0,
                    },
                    {
                        "ticker": "BBB",
                        "roe": 11.0,
                        "debt_to_equity": 1.0,
                    },
                ],
                "criteria": {
                    "min_roe": 15.0,
                    "max_debt_to_equity": 3.0,
                },
            },
            "outputs": {
                "expected_tickers": ["AAA"],
                "required_facts": [
                    "AAA",
                    "BBB",
                ],
            },
        },
    ],
    "management_research": [
        {
            "inputs": {
                "company ticker": f"{configs.ticker}"
            },
            "outputs": {
                "required_facts": [
                    "Management Discussion and Analysis",
                    "independent board",
                    "audit committee",
                    "Appointment",
                    "Financial Statements",
                    "Independent auditors report"
                ],
                "reference_evidence": [
                    {
                        "source": "Annual Report 2025-26",
                        "section": "Corporate Governance",
                        "text": "Certificate of Non-Disclosure of Directors, Compliance"
                    },
                    {
                        "source": "Annual Report 2025-26",
                        "section": "Management Discussion and Analysis",
                        "text": "Corporate Governance, Audit Committee, Financial Statements, Appointments"
                    },
                    {
                        "source": "Annual Report 2025-26",
                        "section": "Auditors Report",
                        "text": "Key Audit Matter, Auditor's Response"
                    }
                ]
            },
        },
    ],
    "report_writer": [
        {
            "inputs": {
                "company": "Example Finance Ltd",
                "research_findings": [
                    "Revenue increased 12% year over year.",
                    "The annual report describes an audit committee.",
                ],
                "report_sections": [
                    "Financial Performance",
                    "Management and Governance",
                    "Risks",
                ],
            },
            "outputs": {
                "required_facts": [
                    "12%",
                    "Financial Performance",
                    "Management and Governance",
                    "Risks",
                ],
            },
        },
    ],
}


def create_datasets():
    client = Client()

    for role, dataset_name in DATASETS.items():

        # Delete existing dataset if present
        if client.has_dataset(dataset_name=dataset_name):
            client.delete_dataset(
                dataset_name=dataset_name
            )
            print(f"Deleted dataset: {dataset_name}")

        # Create a fresh dataset
        dataset = client.create_dataset(
            dataset_name=dataset_name,
            description=(
                f"Independent evaluation of the "
                f"{role} subagent."
            ),
        )

        # Insert all test cases
        for case in CASES[role]:
            client.create_example(
                inputs=case["inputs"],
                outputs=case["outputs"],
                dataset_id=dataset.id,
            )

        print(
            f"Created {dataset_name} "
            f"with {len(CASES[role])} examples"
        )


if __name__ == "__main__":
    create_datasets()