"""Safe mathematical calculator tool using asteval (never unrestricted eval/exec)."""

import re
from asteval import Interpreter
from langchain_core.tools import tool
from pydantic import BaseModel, Field


ALLOWED_EXPR_PATTERN = re.compile(r"^[0-9+\-*/().,%\s^a-zA-Z_]+$")


class CalculatorInput(BaseModel):
    expression: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Mathematical expression to evaluate safely, e.g. '(125 * 4.5) + sqrt(144)'.",
    )


def safe_calculate(expression: str) -> dict:
    cleaned = expression.strip().replace("^", "**")
    if len(cleaned) > 200 or not ALLOWED_EXPR_PATTERN.match(cleaned):
        raise ValueError("Invalid characters or expression length exceeds 200 characters.")
    if "__" in cleaned or "import" in cleaned or "open" in cleaned:
        raise ValueError("Disallowed token in mathematical expression.")

    aeval = Interpreter(use_numpy=False, max_time=1.0)
    result = aeval(cleaned, show_errors=False)
    if aeval.error:
        msg = "; ".join(str(err.get_error()[1]) for err in aeval.error)
        raise ValueError(f"Calculation error: {msg}")
    if result is None:
        raise ValueError("Expression did not produce a numeric result.")
    return {"expression": expression, "result": result}


@tool("calculator", args_schema=CalculatorInput)
def calculator_tool(expression: str) -> dict:
    """Safely evaluate mathematical expressions such as arithmetic, percentages, powers, and sqrt."""
    return safe_calculate(expression)
