"""
[INPUT]: 从 src/patina.py 读取扫描图指纹。通过 BLENDER 或 PATH 查找 Blender。
[OUTPUT]: materials 下载并校验材质。其他命令在 output/ 构建、核验或拍摄。
[POS]: 仅显式准备材质时联网。src/campus.py 在 Blender 中执行场景操作。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import argparse
import ast
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT/'output/Xiushan.blend'


def materials(download):
    module = ast.parse((ROOT/'src/patina.py').read_text('utf8'))
    maps = next(ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'MAPS')
    for asset, hashes in maps.items():
        if not re.fullmatch(r'[a-z0-9_]+', asset):
            raise ValueError('无效材质名')
        for channel, digest in zip(('diff', 'rough'), hashes, strict=True):
            path = ROOT/'materials'/f'{asset}_{channel}_1k.jpg'
            if path.exists():
                data = path.read_bytes()
            elif download:
                url = f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{path.name}'
                with urlopen(url, timeout=45) as response:
                    data = response.read()
            else:
                raise SystemExit('缺少扫描图。请先运行 python tools/build.py materials')
            if sha256(data).hexdigest() != digest:
                raise ValueError(f'扫描图指纹不符，未写入 {path.name}')
            if not path.exists():
                path.write_bytes(data)
            print('SHA256 OK', path.name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('task', choices=['materials', 'build', 'check', 'preview', 'panorama'])
    parser.add_argument('--view', type=int, default=9, choices=range(1, 33))
    parser.add_argument('--gpu', action='store_true', help='使用 NVIDIA OptiX 渲染')
    options = parser.parse_args()
    if options.task == 'materials':
        return materials(download=True)
    if options.task == 'build':
        materials(download=False)
    blender = os.environ.get('BLENDER') or shutil.which('blender')
    if not blender:
        parser.error('请在 BLENDER 指定 Blender 5.3.1 可执行文件路径。')
    SCENE.parent.mkdir(exist_ok=True)
    tasks = ['build', 'check'] if options.task == 'build' else [options.task]
    for task in tasks:
        command = [blender, '-b', '--factory-startup']
        if task != 'build':
            if not SCENE.is_file():
                parser.error('请先运行 python tools/build.py build')
            command.append(str(SCENE))
        command.extend(['--python-exit-code', '1', '-P', str(ROOT/'src/campus.py'), '--', task, str(options.view)])
        if options.gpu:
            command.append('--gpu')
        subprocess.run(command, check=True, cwd=ROOT)


if __name__ == '__main__':
    main()
