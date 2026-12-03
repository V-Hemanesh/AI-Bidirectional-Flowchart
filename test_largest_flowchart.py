import sys
sys.path.insert(0, '.')

from modules.ast_parser import parse_python_code
from modules.flowchart_renderer import render_flowchart

code = """def main():
    a, b, c = map(float, input("Enter a, b, c: ").split())
    if A > B:
        if A > C:
            print("A is largest")
        else:
            print("C is largest")
    else:
        if B > C:
            print("B is largest")
        else:
            print("C is largest")"""

r = parse_python_code(code)
print("AST Valid:", r['valid'])
print("Nodes Count:", len(r['graph']['nodes']))
print("Edges Count:", len(r['graph']['edges']))

svg, _ = render_flowchart(r['graph'])
print("def main in SVG:", 'def main' in svg)
print("SVG Generated Length:", len(svg))
