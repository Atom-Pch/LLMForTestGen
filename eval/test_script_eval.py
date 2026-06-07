import json
import requests
from deepeval import assert_test
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import GEval


playwright_metric = GEval(
    name="Playwright_Code_Validity",
    criteria="Determine if the actual output is a valid Playwright test script that accurately automates the provided JSON test cases." \
    " It must use proper locators, assertions, and contain NO conversational text.",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=0.8,
)

code_completeness_metric = GEval(
    name="Code_Completeness",
    criteria="Determine if the Playwright script implements a distinct, fully-coded automated test for EVERY single test case provided in the JSON input." \
    " It must not skip cases, combine them improperly, or leave 'TODO' comments in place of actual test logic.",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=0.9,
)


def test_playwright_script_generation():
    with open("script.json", "r") as f:
        test_cases = json.load(f)

    actual_code_string = test_cases.get("code", "")

    test_case = LLMTestCase(input=json.dumps(test_cases), actual_output=actual_code_string)

    assert_test(test_case, [playwright_metric, code_completeness_metric])
