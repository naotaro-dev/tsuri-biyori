"""気象庁「潮位表」テキストデータ版から、アプリ用の潮位JSONを作る（今年と来年の1年分ずつ）。
出典：気象庁ホームページ「潮位表」（天文潮位の予測値）。政府標準利用規約に基づき利用。
"""
import json, os, sys, urllib.request, datetime

STATIONS = {  # 地点記号: 地点名
    'B2': '留萌', 'IK': '石狩新港', 'B3': '小樽', 'Z8': '忍路', 'B5': '岩内',
    'A8': '室蘭', 'SO': '白老', 'TM': '苫小牧西', 'C8': '苫小牧東', 'A9': '浦河',
    'B6': '寿都', 'SE': '瀬棚', 'A3': '森',
}
HOSTS = ['https://www.data.jma.go.jp', 'https://ds.data.jma.go.jp']
JST = datetime.timezone(datetime.timedelta(hours=9))
year = datetime.datetime.now(JST).year

def fetch(y, code):
    err = None
    for h in HOSTS:
        url = f'{h}/kaiyou/data/db/tide/suisan/txt/{y}/{code}.txt'
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'tsuri-biyori (github actions)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('ascii', 'replace')
        except Exception as e:
            err = f'{url}: {e}'
    print('  取得できず', err)
    return None

def parse(text):
    out = {}
    for line in text.splitlines():
        if len(line) < 136:
            continue
        try:
            hourly = [int(line[i*3:i*3+3]) for i in range(24)]
            d = datetime.date(2000 + int(line[72:74]), int(line[74:76]), int(line[76:78]))
        except ValueError:
            continue
        def ev(base):
            r = []
            for k in range(4):
                t, v = line[base+k*7:base+k*7+4], line[base+k*7+4:base+k*7+7]
                if t.strip() in ('9999', '') or v.strip() in ('999', ''):
                    continue
                hh, mm = int(t[:2] or 0), int(t[2:] or 0)   # 例：'18 3' → 18:03
                r.append([f'{hh:02d}:{mm:02d}', int(v)])
            return r
        out[d.isoformat()] = {'h': hourly, 'hi': ev(80), 'lo': ev(108)}
    return out

os.makedirs('tide', exist_ok=True)
ok = 0
for code, name in STATIONS.items():
    days = {}
    for y in (year, year + 1):
        t = fetch(y, code)
        if t:
            days.update(parse(t))
    print(code, name, len(days), '日分')
    if not days:
        continue
    ok += 1
    with open(f'tide/{code}.json', 'w', encoding='utf-8') as f:
        json.dump({'code': code, 'name': name, 'src': '気象庁「潮位表」', 'days': days}, f, ensure_ascii=False, separators=(',', ':'))
if ok == 0:
    sys.exit('どの地点も取得できませんでした')
with open('tide/index.json', 'w', encoding='utf-8') as f:
    json.dump({'updated': datetime.datetime.now(JST).isoformat(timespec='minutes'), 'years': [year, year + 1], 'stations': STATIONS}, f, ensure_ascii=False)
