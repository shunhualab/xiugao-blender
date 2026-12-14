"""
[INPUT]: 读取模块索引、4K 选片与 8K 全景清单、网页链接及可选的 Git 索引。
[OUTPUT]: 校验展片与发布范围。--zip 打包。--pages 更新 README。--index 比对 Git 文件列表。
[POS]: 只依赖标准库，不启动 Blender。场景内部校验由 build.py check 负责。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import argparse
import ast
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ('[INPUT]', '[OUTPUT]', '[POS]', '[PROTOCOL]: Update this header on change, then check AGENTS.md')
ENTRIES = {'README.md': '展览入口', 'README.en.md': 'Exhibition'}
FILES = {
    '': '.gitattributes .gitignore README.md README.en.md PUBLISH.md THIRD_PARTY.md LICENSE.md',
    'tools': 'build.py check.py',
    'survey': 'hills.npz valley.npz terrain.xyz sites.json palette.json',
    'manifests': 'selection.json panoramas.json',
    'docs': '.nojekyll index.html rights.html exhibit.css exhibit.js panorama.js mark.svg title.ttf OFL.txt process.md',
    'docs/gallery': 'court.webp court-preview.webp court-cube.webp square.webp square-preview.webp square-cube.webp',
}


def text(name):
    return (ROOT/name).read_text(encoding='utf8')


def require(valid, message):
    if not valid:
        raise ValueError(message)


def verify_image(record, name, size, projected=False):
    path = f'docs/gallery/{name}.webp'
    require(record['file'] == path, f'展片路径不符 {name}')
    if not projected:
        require((record['samples'], record['style'], record['passes']) == (96, 'DLSS 5 Natural', 1),
                f'渲染或处理记录不符 {name}')
    data = (ROOT/path).read_bytes()
    require(data[:4] == b'RIFF' and data[8:16] == b'WEBPVP8 ' and data[23:26] == b'\x9d\x01\x2a',
            f'需要单帧 VP8 WebP {name}')
    dimensions = tuple(int.from_bytes(data[offset:offset+2], 'little') & 0x3fff for offset in (26, 28))
    require(dimensions == size == (record['width'], record['height']), f'尺寸不符 {name}')
    require(sha256(data).hexdigest() == record['sha256'], f'文件指纹不符 {name}')


def public_files(shots):
    names = {posixpath.join(folder, name) for folder, items in FILES.items() for name in items.split()}
    names.update(posixpath.join(folder, 'AGENTS.md') for folder in (*FILES, 'src', 'materials'))
    sources = re.findall(r'^- `([a-z_]+\.py)`', text('src/AGENTS.md'), re.MULTILINE)
    require('campus.py' in sources and 'patina.py' in sources, '请检查源码索引')
    names.update('src/'+name for name in sources)
    require(len(shots) == len({shot['id'] for shot in shots}) == 7, '选片应为七个不同机位')
    for shot in shots:
        number = shot['id']
        require(re.fullmatch(r'A(0[1-9]|[12][0-9]|3[0-2])', number), f'无效机位 {number}')
        verify_image(shot, number, (3840, 2160))
        names.add(shot['file'])
    rooms = json.loads(text('manifests/panoramas.json'))
    require([room['id'] for room in rooms] == ['court-preview', 'square-preview', 'court', 'square'],
            '全景机位或封面缺失')
    for room in rooms:
        name = room['id']
        if name.endswith('-preview'):
            verify_image(room, name, (3840, 2160))
        else:
            require(room['tiles'] == [3, 2], '全景分块记录不符')
            verify_image(room, name, (8192, 4096))
            verify_image(room['cube'], name+'-cube', (7680, 5120), projected=True)
    return names


class Exhibition(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.shots = []
        self.rooms = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        require(tag != 'video' and 'srcset' not in fields, '站点只提供原尺寸静帧和全景')
        if 'id' in fields:
            require(fields['id'] not in self.ids, f'页面标识重复 {fields["id"]}')
            self.ids.add(fields['id'])
        self.links.extend(fields[attr] for attr in ('src', 'href') if attr in fields)
        if 'data-shot' in fields:
            self.shots.append((fields['data-shot'], fields['data-title'], fields['data-meta'], 'docs/'+fields['href']))
        if 'data-pano' in fields:
            self.rooms.append(fields['data-pano'])
            self.links.append(f"gallery/{fields['data-pano']}-cube.webp")


def check_links(names, shots):
    page = Exhibition()
    page.feed(text('docs/index.html'))
    expected = [(item['id'], item['title'], f"{item['height_m']:g} m  ·  {item['lens_mm']:g} mm", item['file']) for item in shots]
    require(page.shots == expected, '页面与选片清单不符')
    require(page.rooms == ['court', 'square'], '全景清单不符')
    require('rights.html' in page.links, '展览缺少版权入口')
    rights = Exhibition()
    rights.feed(text('docs/rights.html'))
    links = {'docs/index.html': page.links, 'docs/exhibit.css': re.findall(r'url\([\'"]?([^\'")]+)', text('docs/exhibit.css'))}
    links['docs/rights.html'] = rights.links
    for name in names:
        if name.endswith('.md'):
            links[name] = re.findall(r'\]\(([^)]+)\)', text(name))
    for source, targets in links.items():
        for target in targets:
            address = urlsplit(target)
            if address.scheme == 'https' and address.netloc:
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(source), address.path)) if address.path else source
            require(path in names, f'未发布链接 {source} → {target}')
            if path == 'docs/index.html' and address.fragment:
                require(address.fragment in page.ids, f'网页锚点不存在 {target}')


def validate():
    shots = json.loads(text('manifests/selection.json'))
    names = public_files(shots)
    for name in sorted(names):
        path = ROOT/name
        require(path.is_file() and path.resolve() == path and path.stat().st_size, f'需要本地文件 {name}')
        if path.suffix in {'.py', '.js', '.css', '.html'}:
            content = text(name)
            require(len(content.splitlines()) <= 800, f'文件过长 {name}')
            header = ast.get_docstring(ast.parse(content, filename=name)) if name.endswith('.py') else content[:600]
            require(header and all(field in header for field in HEADERS), f'文件头缺失 {name}')
        if name.endswith('AGENTS.md'):
            require(HEADERS[-1] in text(name), f'目录索引缺少协议 {name}')
    sites = json.loads(text('survey/sites.json'))['buildings']
    require(len(sites) == len({site['id'] for site in sites}) == 34, '场地清单不符')
    require(len(text('survey/terrain.xyz').splitlines()) == 97*121, '地形点数不符')
    check_links(names, shots)
    print(f'已验证 {len(names)} 个发布文件，{len(shots)} 个航拍机位，2 个全景。')
    return names


def pages(repository):
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*/[\w-][\w.-]*', repository, re.ASCII), '请使用 用户名/仓库名')
    owner, project = repository.split('/')
    url = f'https://{owner.lower()}.github.io/{project}/'
    replacements = {}
    for name, label in ENTRIES.items():
        pattern = rf'\[{label}\]\([^)]+\)'
        updated, count = re.subn(pattern, f'[{label}]({url})', text(name))
        require(count == 1, f'请核对 {name} 的展览入口')
        replacements[name] = updated
    for name, content in replacements.items():
        (ROOT/name).write_text(content, encoding='utf8', newline='\n')
    print('展览入口已更新', url)


def package(names):
    target = ROOT/'output/Xiushan-Through-the-Lens.zip'
    target.parent.mkdir(exist_ok=True)
    temporary = target.with_suffix('.part.zip')
    with ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as archive:
        for name in sorted(names):
            archive.write(ROOT/name, name)
    with ZipFile(temporary) as archive:
        require(set(archive.namelist()) == names and archive.testzip() is None, '压缩包校验失败')
    temporary.replace(target)
    print(f'{target}  {target.stat().st_size/1024**2:.2f} MiB')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', action='store_true', help='按清单打包独立仓库')
    parser.add_argument('--index', action='store_true', help='核对独立仓库 Git 索引与发布清单')
    parser.add_argument('--pages', metavar='OWNER/REPO', help='将中英文 README 展览入口指向 GitHub 项目站')
    options = parser.parse_args()
    files = validate()
    if options.index:
        require((ROOT/'.git').exists(), '请在独立仓库中检查索引')
        tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode('utf8')
        difference = set(tracked.rstrip('\0').split('\0')) ^ files
        require(not difference, f'Git 文件列表与发布清单不符 {sorted(difference)}')
        subprocess.run(['git', 'diff', '--exit-code', '--quiet'], cwd=ROOT, check=True)
        print('Git 索引与公开文件一致。')
    if options.pages:
        pages(options.pages)
    if options.zip:
        package(files)
