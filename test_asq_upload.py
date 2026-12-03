import io
import json
import urllib.request
from PIL import Image, ImageDraw

img = Image.new('RGB', (600, 700), color='white')
draw = ImageDraw.Draw(img)

draw.text((200, 20), "Flowchart of a simple process", fill='black')
draw.text((250, 60), "Start", fill='black')
draw.text((230, 110), "Read A, B, C", fill='black')
draw.text((220, 180), "Is A > B", fill='black')
draw.text((100, 260), "Is B > C", fill='black')
draw.text((340, 260), "Is A > C", fill='black')
draw.text((30, 350), 'Print "B is the largest number"', fill='black')
draw.text((200, 350), 'Print "C is the largest number"', fill='black')
draw.text((370, 350), 'Print "A is the largest number"', fill='black')
draw.text((250, 440), "Stop", fill='black')

buf = io.BytesIO()
img.save(buf, format='JPEG')
img_bytes = buf.getvalue()

boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = (
    f'--{boundary}\r\n'
    'Content-Disposition: form-data; name="image"; filename="Flowchart-ASQ-Featured.jpg"\r\n'
    'Content-Type: image/jpeg\r\n\r\n'
).encode('utf-8') + img_bytes + f'\r\n--{boundary}--\r\n'.encode('utf-8')

req = urllib.request.Request(
    'http://127.0.0.1:5000/api/flowchart-to-code',
    data=body,
    headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
)

res = urllib.request.urlopen(req)
data = json.loads(res.read().decode('utf-8'))
print('Status:', res.getcode())
print('Success:', data.get('success'))
print('Generated Python Code:\n', data.get('code'))
