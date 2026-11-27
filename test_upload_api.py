import io
import json
import urllib.request
from PIL import Image, ImageDraw

# Create synthetic flowchart image: Start -> Process -> End
img = Image.new('RGB', (400, 400), color='white')
draw = ImageDraw.Draw(img)
draw.ellipse([100, 30, 300, 90], outline='black', width=3)
draw.rectangle([100, 150, 300, 230], outline='black', width=3)
draw.line([200, 90, 200, 150], fill='black', width=3)
draw.ellipse([100, 290, 300, 350], outline='black', width=3)
draw.line([200, 230, 200, 290], fill='black', width=3)

buf = io.BytesIO()
img.save(buf, format='PNG')
img_bytes = buf.getvalue()

boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = (
    f'--{boundary}\r\n'
    'Content-Disposition: form-data; name="image"; filename="test.png"\r\n'
    'Content-Type: image/png\r\n\r\n'
).encode('utf-8') + img_bytes + f'\r\n--{boundary}--\r\n'.encode('utf-8')

req = urllib.request.Request(
    'http://127.0.0.1:5000/api/flowchart-to-code',
    data=body,
    headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
)

res = urllib.request.urlopen(req)
print('Status:', res.getcode())
data = json.loads(res.read().decode('utf-8'))
print('Success:', data.get('success'))
print('Generated Code:\n', data.get('code'))
