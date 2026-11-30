import sys
sys.path.insert(0, '.')

from modules.ast_parser import parse_python_code
from modules.flowchart_renderer import render_flowchart
from modules.ai_analyzer import analyze_code_with_ai

code = """N = int(input("Read N: "))
i = 2
sum = 0
while i <= N:
    if i % 2 == 0:
        sum = sum + i
    i = i + 1
print("Print Sum:", sum)"""

r = parse_python_code(code)
print("AST Valid:", r['valid'])
print("Nodes Count:", len(r['graph']['nodes']))
print("Edges Count:", len(r['graph']['edges']))

svg, _ = render_flowchart(r['graph'])
print("SVG Generated Successfully!")
print("SVG Length:", len(svg))

ai = analyze_code_with_ai(code, r['graph'])
print("AI Summary:", ai['summary'])
print("AI Time Complexity:", ai['time_complexity'])
print("AI Space Complexity:", ai['space_complexity'])
