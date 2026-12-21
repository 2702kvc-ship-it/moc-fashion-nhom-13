"""Téléchargement ponctuel des photos de démonstration, conservées localement."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent / 'static' / 'img'
PHOTOS = {
    'hero.jpg': ('photo-1483985988355-763728e1935b', 1400),
    'story.jpg': ('photo-1441986300917-64674bd600d8', 1000),
    'p1.jpg': ('photo-1596755094514-f87e34085b2c', 800),
    'p2.jpg': ('photo-1595777457583-95e059d581b8', 800),
    'p3.jpg': ('photo-1624378439575-d8705ad7ae80', 800),
    'p4.jpg': ('photo-1521572163474-6864f9cf17ab', 800),
    'p5.jpg': ('photo-1591047139829-d91aecb6caea', 800),
    'p6.jpg': ('photo-1544816155-12df9643f363', 800),
    'p7.jpg': ('photo-1583496661160-fb5886a0aaaa', 800),
    'p8.jpg': ('photo-1434389677669-e08b4cac3105', 800),
}

def download(item):
    name, (photo, width) = item
    target = ROOT / name
    if target.exists() and target.stat().st_size > 10000:
        return f'{name}: existing'
    url = f'https://images.unsplash.com/{photo}?auto=format&fit=crop&w={width}&q=85'
    request = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read()
    if len(data) < 10000:
        raise RuntimeError(f'Unexpected image: {name}')
    target.write_bytes(data)
    return f'{name}: {len(data)} bytes'

if __name__ == '__main__':
    ROOT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        for result in pool.map(download, PHOTOS.items()):
            print(result)
