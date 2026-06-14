import json
import re
from pathlib import Path
from datetime import datetime

raw_data = [
  {
    "uid": "U001",
    "time": "2026/6/2 09:15",
    "action": "chat",
    "content": "  嗯嗯…那个…帮我把　文档　导出成 PDF 吧！！  "
  },
  {
    "uid": "U001",
    "time": "2026-06-02T09:16:00",
    "action": "chat",
    "content": "啊不是 word 是 wps 啦 @@@"
  },
  {
    "uid": "U002",
    "time": "2026年6月2日 10:00",
    "action": "click",
    "content": "设置->隐私->***清除缓存***"
  },
  {
    "uid": "U001",
    "time": "2026/6/2 09:15",
    "action": "chat",
    "content": "  嗯嗯…那个…帮我把　文档　导出成 PDF 吧！！  "
  },
  {
    "uid": "U003",
    "time": "",
    "action": "chat",
    "content": "呃…就是…能不能别每次弹窗啊😅"
  },
  {
    "user_id": "U004",
    "timestamp": "2026-06-02 14:30:00",
    "type": "voice",
    "text": "然后然后然后帮我查一下那个麒麟系统怎么装驱动"
  }
]

def clean_text(text):
    text = re.sub(r'[　\s]+', ' ', text)
    text = re.sub(r'…+', '，', text)
    text = re.sub(r'！+', '！', text)
    text = re.sub(r'@+', '', text)
    text = re.sub(r'\*\*\*.*?\*\*\*', '', text)
    text = re.sub(r'然后然后然后', '然后', text)
    text = re.sub(r'嗯嗯', '嗯', text)
    text = text.replace('啦', '').replace('啊', '')
    text = re.sub(r'[\U0001F600-\U0001F64F]', '', text)
    return text.strip()

def normalize_time(time_str):
    if not time_str:
        return ''
    time_str = re.sub(r'[年月]', '/', time_str)
    time_str = re.sub(r'日', ' ', time_str)
    time_str = re.sub(r'T', ' ', time_str)
    return time_str.strip()

cleaned = []
seen = set()

for item in raw_data:
    uid = item.get('uid') or item.get('user_id', '')
    if not uid:
        continue
    
    action = item.get('action') or item.get('type', '')
    content = item.get('content') or item.get('text', '')
    time_field = item.get('time') or item.get('timestamp', '')
    
    if not content or not content.strip():
        continue
    
    content = clean_text(content)
    if not content:
        continue
    
    time_normalized = normalize_time(time_field)
    
    key = (uid, content, action)
    if key in seen:
        continue
    seen.add(key)
    
    cleaned.append({
        'uid': uid,
        'time': time_normalized,
        'action': action if action else 'unknown',
        'content': content
    })

output_dir = Path(__file__).parent / "output"
output_dir.mkdir(exist_ok=True)
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

with open(output_dir / f'cleaned_behavior_{timestamp}.json', 'w', encoding='utf-8') as f:
    json.dump(cleaned, f, ensure_ascii=False, indent=2)

with open(output_dir / f'cleaned_behavior_{timestamp}.csv', 'w', encoding='utf-8-sig') as f:
    f.write("uid,time,action,content\n")
    for item in cleaned:
        f.write(f"{item['uid']},{item['time']},{item['action']},{item['content']}\n")

print(f"✅ 清洗完成: {len(cleaned)} 条记录")
print(f"   原始: {len(raw_data)} 条")
print(f"   去除: {len(raw_data) - len(cleaned)} 条(重复/空内容/无效用户)")