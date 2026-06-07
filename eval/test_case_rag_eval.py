from typing import List, Optional
import json
from pydantic import BaseModel
from deepeval import assert_test
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import JsonCorrectnessMetric, GEval


# --- 1. SCHEMAS ---
class TestCaseItem(BaseModel):
    id: str
    scenario: str 
    prerequisites: Optional[List[str]]
    steps: List[str]
    data: Optional[List[str]]
    expected: List[str]
    actual: None
    status: None


class TestCaseWrapper(BaseModel):
    cases: List[TestCaseItem]


# --- 2. METRICS ---
json_metric = JsonCorrectnessMetric(
    expected_schema=TestCaseWrapper, include_reason=True
)

null_columns_metric = GEval(
    name="None_Columns",
    criteria="Ensure that 'actual', 'status', and any other custom columns are strictly null.",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=1.0,
)

test_case_quality_metric = GEval(
    name="QA_Test_Case_Quality",
    criteria="Evaluate if the test cases comprehensively cover positive, negative, and edge cases for the given requirement. " \
    "Steps must be actionable and expected results must be objectively verifiable.",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=0.8,
)

no_placeholders_metric = GEval(
    name="No_Placeholders",
    criteria="Ensure test cases contains strictly concrete, realistic data. " \
    "Test cases MUST NOT contain any explanatory abbreviations like 'e.g.', 'i.e.', or 'like'.",
    evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=1.0, 
)

context_adherence_metric = GEval(
    name="Context_Adherence",
    criteria="Evaluate if the test cases are strictly grounded in the provided retrieval context. " \
    "Penalize the output heavily if it hallucinates features, UI elements, or business logic not explicitly mentioned or reasonably implied by the context.",
    evaluation_params=[
        LLMTestCaseParams.INPUT,
        LLMTestCaseParams.ACTUAL_OUTPUT,
        LLMTestCaseParams.RETRIEVAL_CONTEXT,
    ],
    threshold=0.9,
)

# --- 3. TEST CASES ---
def test_json_test_case_generation():
    user_requirement = "View Course Statistics"

    with open("case.json", "r") as f:
        api_data = json.load(f)

    retrieved_context = api_data.get("retrieved_context", [])
    cleaned_actual_output = json.dumps({"cases": api_data.get("cases", [])})

    test_case = LLMTestCase(
        input=user_requirement,
        actual_output=cleaned_actual_output,
        retrieval_context=retrieved_context,  # <--- Pass the context here as a list
    )

    # Validates both the schema structure and the logical quality simultaneously
    assert_test(
        test_case,
        [
            json_metric,
            null_columns_metric,
            test_case_quality_metric,
            no_placeholders_metric,
            context_adherence_metric,
        ],
    )
