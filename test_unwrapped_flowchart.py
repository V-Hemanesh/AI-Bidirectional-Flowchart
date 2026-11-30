import urllib.request
import json

code = """def main():
    value = input("Input Value: ")
    if top == max - 1:
        print("overflow")
    else:
        top = top + 1
        Stack[top] = Value
        print("Value is Inserted")"""

req = urllib.request.Request(
    'http://127.0.0.1:5000/api/code-to-flowchart',
    data=json.dumps({'code': code}).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)

res = urllib.request.urlopen(req)
data = json.loads(res.read().decode('utf-8'))

print('Status:', res.getcode())
print('Success:', data.get('success'))
print('Nodes Count:', data.get('node_count'))
print('Edges Count:', data.get('edge_count'))

svg = data.get('svg', '')
print('def main in SVG:', 'def main' in svg)
print('is top == max - 1 in SVG:', 'is top == max - 1' in svg)
print('Yes branch in SVG:', 'Yes' in svg)
print('No branch in SVG:', 'No' in svg)
print('SVG Length:', len(svg))
