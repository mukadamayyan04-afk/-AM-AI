"""Explicit allowlist of deterministic, side-effect-free built-in tools."""
import math
import ast
import operator

class ToolCallError(ValueError):
    pass

_BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}

def _safe_number(node, depth=0):
    if depth > 12:
        raise ToolCallError("Expression is too complex")
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        value = node.value
    elif isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _safe_number(node.left, depth + 1), _safe_number(node.right, depth + 1)
        if isinstance(node.op, ast.Pow) and abs(right) > 8:
            raise ToolCallError("Exponent is outside the allowed range")
        value = _BINOPS[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        value = _UNARY[type(node.op)](_safe_number(node.operand, depth + 1))
    else:
        raise ToolCallError("Only numeric literals and basic arithmetic are allowed")
    if isinstance(value, complex) or not math.isfinite(value) or abs(value) > 1e15:
        raise ToolCallError("Result exceeds the allowed range")
    return value

def calculator(expression):
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 160:
        raise ToolCallError("expression must be a non-empty string of at most 160 characters")
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_number(tree.body)
    except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
        raise ToolCallError("Invalid arithmetic expression") from exc
    return {"result": result}

def text_stats(text):
    if not isinstance(text, str) or len(text) > 20000:
        raise ToolCallError("text must be a string of at most 20000 characters")
    words = text.split()
    return {"characters": len(text), "words": len(words), "lines": len(text.splitlines())}

class SafeToolRegistry:
    """No dynamic imports, shell, filesystem, network, or arbitrary code execution."""
    def __init__(self):
        self._tools = {
            "calculator": (calculator, {"expression": "string"}),
            "text_stats": (text_stats, {"text": "string"}),
        }
    def definitions(self):
        return [{"name": name, "arguments": schema} for name, (_, schema) in sorted(self._tools.items())]
    def call(self, name, arguments):
        if name not in self._tools:
            raise ToolCallError(f"Tool is not allowlisted: {name}")
        if not isinstance(arguments, dict):
            raise ToolCallError("Tool arguments must be a JSON object")
        fn, schema = self._tools[name]
        if set(arguments) != set(schema):
            raise ToolCallError(f"Expected exactly these arguments: {', '.join(schema)}")
        return fn(**arguments)