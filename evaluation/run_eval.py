# evaluation/run_eval.py

import argparse

from dotenv import load_dotenv
from langsmith import evaluate

from evaluation.datasets import DATASETS
from evaluation.evaluators import (
    evaluate_required_facts,
    evaluate_screening_results,
)
from evaluation.llm_judge import llm_judge
from evaluation.targets import (
    #run_stock_filter,
    run_management_research,
    #run_report_writer,
)

load_dotenv(override=True)

TARGETS = {
    #"stock_filter": run_stock_filter,
    "management_research": run_management_research,
    #"report_writer": run_report_writer,
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--agent",
        required=True,
        choices=TARGETS.keys(),
    )
    args = parser.parse_args()

    role = args.agent
    evaluators = [evaluate_required_facts]

    if role == "stock_filter":
        evaluators.append(evaluate_screening_results)
    else:
        evaluators.append(llm_judge(role))

    results = evaluate(
        TARGETS[role],
        data=DATASETS[role],
        evaluators=evaluators,
        experiment_prefix=f"{role}-evaluation",
        max_concurrency=1,
    )

    print(results)


if __name__ == "__main__":
    main()