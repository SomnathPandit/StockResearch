# evaluation/llm_judge.py

import os

from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI


class JudgeResult(BaseModel):
    score: float = Field(ge=0, le=1)
    rationale: str
    unsupported_claims: list[str] = Field(
        default_factory=list
    )


def llm_judge(role: str):
    model_name = os.getenv(
        "EVAL_MODEL",
        os.getenv("WORKING_MODEL", "gpt-4.1-mini"),
    )

    judge_model = ChatOpenAI(
        model=model_name,
        temperature=0,
    ).with_structured_output(JudgeResult)

    def evaluate(run, example):
        # actual = (run.outputs or {}).get("output", "")
        # reference = example.outputs or {}
        # inputs = example.inputs or {}

        inputs = example.inputs or {}
        actual = (run.outputs or {}).get("output", "")
        # Evidence produced by the agent, if available
        actual_evidence = (run.outputs or {}).get("evidence", [])

        # Ground truth from LangSmith dataset
        reference = example.outputs or {}
        reference_evidence = reference.get("reference_evidence", [])

        prompt = f"""
            You are an independent evaluator for a stock research
            AI system.

            Role being evaluated: {role}

            Test input:
            {inputs}

            Reference evidence/criteria:
            {reference_evidence}

            Actual agent output:
            {actual}

            AGENT SUPPORTING EVIDENCE:
            {actual_evidence}

            Score from 0 to 1 based on:
            - factual correctness
            - adherence to the task
            - completeness against the reference criteria
            - unsupported or fabricated claims

            For management research, conclusions must be supported
            by the supplied evidence. Do not infer misconduct or
            integrity failures without credible supporting evidence.

            For report writing, do not reward polished language
            if the report introduces unsupported facts.

            A score of 1 means all material criteria are met.
            A score of 0 means the result is materially incorrect
            or unusable.

            List material unsupported claims separately.
            """

        result = judge_model.invoke(prompt)

        return {
            "key": "llm_judge_score",
            "score": result.score,
            "comment": (
                f"{result.rationale}; "
                f"Unsupported claims: "
                f"{result.unsupported_claims}"
            ),
        }

    return evaluate