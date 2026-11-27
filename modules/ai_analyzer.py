"""
modules/ai_analyzer.py

AI Code & Flowchart Intelligence Analyzer Module.
Provides AST-based algorithm analysis, complexity estimation, logic explanation,
and smart code optimization recommendations.
"""

import ast
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


def analyze_code_with_ai(code: str, graph: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Perform AI logic analysis and complexity estimation on Python code.
    """
    if not code or not code.strip():
        return {
            'time_complexity': 'O(1)',
            'space_complexity': 'O(1)',
            'summary': 'Empty program.',
            'insights': ['No code provided for analysis.'],
            'structure_stats': {'conditionals': 0, 'loops': 0, 'functions': 0, 'assignments': 0}
        }

    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {
            'time_complexity': 'Unknown (Syntax Error)',
            'space_complexity': 'Unknown',
            'summary': f'Syntax error at line {e.lineno}: {e.msg}',
            'insights': ['Fix syntax errors to perform full AI analysis.'],
            'structure_stats': {'conditionals': 0, 'loops': 0, 'functions': 0, 'assignments': 0}
        }

    class ASTVisitor(ast.NodeVisitor):
        def __init__(self):
            self.loop_depth = 0
            self.max_loop_depth = 0
            self.conditionals_count = 0
            self.loops_count = 0
            self.functions_count = 0
            self.assignments_count = 0
            self.io_count = 0

        def visit_If(self, node):
            self.conditionals_count += 1
            self.generic_visit(node)

        def visit_For(self, node):
            self.loops_count += 1
            self.loop_depth += 1
            self.max_loop_depth = max(self.max_loop_depth, self.loop_depth)
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_While(self, node):
            self.loops_count += 1
            self.loop_depth += 1
            self.max_loop_depth = max(self.max_loop_depth, self.loop_depth)
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_FunctionDef(self, node):
            self.functions_count += 1
            self.generic_visit(node)

        def visit_Assign(self, node):
            self.assignments_count += 1
            self.generic_visit(node)

        def visit_AugAssign(self, node):
            self.assignments_count += 1
            self.generic_visit(node)

        def visit_Call(self, node):
            func_name = ''
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            if func_name in ('print', 'input'):
                self.io_count += 1
            self.generic_visit(node)

    visitor = ASTVisitor()
    visitor.visit(tree)

    max_loop_depth = visitor.max_loop_depth
    conditionals_count = visitor.conditionals_count
    loops_count = visitor.loops_count
    functions_count = visitor.functions_count
    assignments_count = visitor.assignments_count
    io_count = visitor.io_count

    # Estimate Time Complexity
    if max_loop_depth == 0:
        time_comp = "O(1) - Constant Time"
    elif max_loop_depth == 1:
        time_comp = "O(N) - Linear Time"
    elif max_loop_depth == 2:
        time_comp = "O(N²) - Quadratic Time"
    else:
        time_comp = f"O(N^{max_loop_depth}) - Polynomial Time"

    # Estimate Space Complexity
    space_comp = "O(1) - Constant Space"
    if assignments_count > 10 or 'list(' in code or '[' in code:
        space_comp = "O(N) - Linear Space"

    # Summary
    summary_parts = []
    if io_count > 0:
        summary_parts.append("receives input/output values")
    if assignments_count > 0:
        summary_parts.append(f"performs {assignments_count} state assignment(s)")
    if conditionals_count > 0:
        summary_parts.append(f"evaluates {conditionals_count} conditional branch(es)")
    if loops_count > 0:
        summary_parts.append(f"executes {loops_count} iterative loop(s) with max depth {max_loop_depth}")
    if functions_count > 0:
        summary_parts.append(f"defines {functions_count} modular function(s)")

    summary_str = "Program " + ", ".join(summary_parts) + "." if summary_parts else "Simple execution program."

    # Insights
    insights = [
        f"Estimated Time Complexity: {time_comp}",
        f"Estimated Space Complexity: {space_comp}"
    ]

    if conditionals_count > 0:
        insights.append("Decision points detected: flowchart includes conditional YES/NO branching.")
    if max_loop_depth >= 2:
        insights.append("AI Optimization Warning: Nested loops detected. Consider algorithmic optimization for large datasets.")
    if io_count > 0:
        insights.append("I/O operations present: Interactive inputs and outputs mapped to parallelogram flowchart nodes.")

    return {
        'time_complexity': time_comp,
        'space_complexity': space_comp,
        'summary': summary_str,
        'insights': insights,
        'structure_stats': {
            'conditionals': conditionals_count,
            'loops': loops_count,
            'functions': functions_count,
            'assignments': assignments_count,
            'io': io_count
        }
    }
