"""
[INPUT]: 读取 geometry.rgba、实景材质槽和 materials/ 内的 Poly Haven 扫描图。
[OUTPUT]: Graph 构造并排版 Cycles 节点。verify_maps 校验打包图、色彩空间与有效连线。
[POS]: 供瓷砖、地面、门窗共用。调用方决定投影、米制比例和实拍校色。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import bpy

from geometry import rgba


LIBRARY = Path(__file__).resolve().parents[1] / 'materials'
MAPS = {
    'cherry_veneer': (
        'd50fed9f9964721d6b18581cadb6d95717a714b85361b22078e7d913ba5ce4d2',
        '25dc671f72a5c78c2fec855b95a009d1c948a9616007887a653c2c695ee1b7a6'),
    'grey_plaster_02': (
        'c455b6513a37908480eedd59f697719649aca97d3c76525718a77d7d600e2d22',
        'bc72ae4ba0d4330af80bc140dab4e3d97f850b9e545b36d21ccb9d9ffa5ef420'),
    'smooth_concrete_floor': (
        '079587ae48fb3e2bfb0d0f9209eb75dc26ee30e213403d96377a30f6f6955092',
        '89082ede1efd3a60fd600a49e381a5822c89ee3bf75456ad883b3057190042a5'),
    'terrazzo_tiles': (
        '462e3e719cda0472a33152523cf5ca2fc660e1c5869348be1609ba3dca12a2ef',
        'cf0cb8525674adeb7da551ed1846c8c4edfd0377a35c6fe94d5f1cb2142c6152'),
}
CHANNELS = {'diff': 'sRGB', 'rough': 'Non-Color'}


def _image(asset, channel):
    path = LIBRARY / f'{asset}_{channel}_1k.jpg'
    digest = MAPS[asset][tuple(CHANNELS).index(channel)]
    image = bpy.data.images.get(path.name)
    if image is None:
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'扫描图指纹错误：{path}')
        image = bpy.data.images.load(str(path))
        image.colorspace_settings.name = CHANNELS[channel]
        image.pack()
        image.filepath_raw = '//../materials/' + path.name
    return image


def _depths(tree):
    sources = defaultdict(list)
    for link in tree.links:
        sources[link.to_node].append(link.from_node)
    depths = {}
    pending = [(node, 0) for node in tree.nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output]
    while pending:
        node, depth = pending.pop()
        if depth <= depths.get(node, -1):
            continue
        if depth >= len(tree.nodes):
            raise ValueError(f'材质节点成环：{node.name}')
        depths[node] = depth
        pending.extend((source, depth + 1) for source in sources[node])
    return depths


def verify_maps():
    used = set()
    for material in bpy.data.materials:
        if not material.get('秀高·饰面'):
            continue
        active = _depths(material.node_tree)
        used.update(node.image for node in active if node.type == 'TEX_IMAGE')
    for asset, hashes in MAPS.items():
        for (channel, space), digest in zip(CHANNELS.items(), hashes):
            name = f'{asset}_{channel}_1k.jpg'
            image = bpy.data.images.get(name)
            if not image or image not in used or not image.packed_file:
                raise ValueError(f'未接入或未打包：{name}')
            if image.colorspace_settings.name != space or sha256(image.packed_file.data).hexdigest() != digest:
                raise ValueError(f'通道色彩空间或文件指纹错误：{name}')
    print('PBR:', len(MAPS) * len(CHANNELS), 'verified packed maps', flush=True)


class Graph:
    def __init__(self, key):
        self.material = bpy.data.materials[key]
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        self.shader = self.node('BsdfPrincipled', key)
        self.shader.inputs['Base Color'].default_value = self.material.diffuse_color
        self.output = self.node('OutputMaterial')
        self.link(self.shader.outputs[0], self.output.inputs['Surface'])

    def node(self, kind, label=''):
        node = self.tree.nodes.new('ShaderNode' + kind)
        node.label = label
        return node

    def link(self, source, target):
        if isinstance(source, bpy.types.NodeSocket):
            self.tree.links.new(source, target)
            return
        if isinstance(source, str):
            source = rgba(source)
        if target.type in {'VECTOR', 'RGBA'}:
            values = (source,) * 3 if isinstance(source, (int, float)) else tuple(source)
            source = values[:3] if target.type == 'VECTOR' else (values + (1,))[:4]
        target.default_value = source

    def math(self, operation, *values, label=''):
        node = self.node('Math', label)
        node.operation = operation
        for index, value in enumerate(values):
            self.link(value, node.inputs[index])
        return node.outputs[0]

    def vector(self, operation, *values, label=''):
        node = self.node('VectorMath', label)
        node.operation = operation
        for index, value in enumerate(values):
            target = 'Scale' if operation == 'SCALE' and index == 1 else index
            self.link(value, node.inputs[target])
        return next(output for output in node.outputs if output.enabled)

    def mix(self, factor, first, second, mode='MIX', label=''):
        node = self.node('MixRGB', label)
        node.blend_type = mode
        for source, target in zip((factor, first, second), node.inputs):
            self.link(source, target)
        return node.outputs[0]

    def map(self, value, lo, hi, start, end, label=''):
        node = self.node('MapRange', label)
        node.clamp = True
        for source, target in zip((value, lo, hi, start, end), node.inputs):
            self.link(source, target)
        return node.outputs[0]

    def noise(self, vector, scale, detail=2.5, roughness=.55, label=''):
        node = self.node('TexNoise', label)
        for source, target in zip((vector, scale, detail, roughness), ('Vector', 'Scale', 'Detail', 'Roughness')):
            self.link(source, node.inputs[target])
        return node.outputs['Fac']

    def xyz(self, vector):
        node = self.node('SeparateXYZ')
        self.link(vector, node.inputs[0])
        return tuple(node.outputs)

    def combine(self, first, second, third):
        node = self.node('CombineXYZ')
        for source, target in zip((first, second, third), node.inputs):
            self.link(source, target)
        return node.outputs[0]

    def texture(self, asset, channel, vector):
        node = self.node('TexImage', f'{asset} · {channel}')
        node.image = _image(asset, channel)
        self.link(vector, node.inputs['Vector'])
        return node.outputs['Color']

    def finish(self):
        depths = _depths(self.tree)
        heights = defaultdict(int)
        for node in list(self.tree.nodes):
            if node not in depths:
                self.tree.nodes.remove(node)
                continue
            depth = depths[node]
            node.location = (640 - 320 * depth, 320 - heights[depth])
            heights[depth] += {'BSDF_PRINCIPLED': 800, 'TEX_IMAGE': 450, 'TEX_NOISE': 520}.get(node.type, 320)
            node.select = False
        self.tree.nodes.active = self.shader
        self.material['秀高·饰面'] = '3.0'
