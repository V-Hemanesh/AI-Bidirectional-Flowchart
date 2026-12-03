import io
import json
import urllib.request
from urllib.error import HTTPError
from PIL import Image, ImageDraw

img = Image.new('RGB', (600, 700), color='white')
draw = ImageDraw.Draw(img)

draw.text((250, 40), "START", fill='black')
draw.text((230, 110), "Input Value", fill='black')
draw.text((220, 180), "top == max - 1", fill='black')
draw.text((80, 280), "Print overflow", fill='black')
draw.text((320, 260), "top = top + 1", fill='black')
draw.text((320, 320), "Stack[top] = Value", fill='black')
draw.text((320, 380), "Print value is inserted", fill='black')
draw.text((250, 460), "STOP", fill='black')

buf = io.BytesIO()
img.save(buf, format='PNG')
img_bytes = buf.getvalue()

boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = (
    f'--{boundary}\r\n'
    'Content-Disposition: form-data; name="image"; filename="fc.jpg"\r\n'
    'Content-Type: image/jpeg\r\n\r\n'
).encode('utf-8') + img_bytes + f'\r\n--{boundary}--\r\n'.encode('utf-8')

req = urllib.request.Request(
    'http://127.0.0.1:5000/api/flowchart-to-code',
    data=body,
    headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
)

try:
    res = urllib.request.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    print('Status:', res.getcode())
    print('Success:', data.get('success'))
    print('Generated Python Code:\n', data.get('code'))
except HTTPError as e:
    print('HTTP Error:', e.code)
    print('Error Body:', e.read().decode('utf-8'))
