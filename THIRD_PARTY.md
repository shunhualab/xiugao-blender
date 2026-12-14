# 素材来源与权利说明 · Credits

[中文介绍](README.md) · [English](README.en.md)

本作品独立制作，与学校及下列项目无隶属关系。项目原创部分适用[非商业使用许可](LICENSE.md)。第三方素材分别适用下列条款。校名、建筑设计、标识等权利归各自权利人。

Original contributions are covered by the [non-commercial license](LICENSE.md). Third-party assets retain their own terms.

## 地形与地类

- [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) 经 AWS Open Data 提供。Terrarium z15 转换为 `survey/terrain.xyz` 中的局部米制高程点。z11 转换为 `survey/hills.npz` 中的远山网格。场景在校内找平，并在外围平滑衔接。
- [Tilezen 署名清单](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)和[数据源](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md)按来源列明条件。全球数据署名如下。

  > Global ETOPO1 terrain data U.S. National Oceanic and Atmospheric Administration
  >
  > United States 3DEP (formerly NED) and global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey.

- © ESA WorldCover project 2021 v200，10 m。[原始 N27E108 分类瓦片](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E108_Map.tif)采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。`survey/valley.npz` 将地类裁剪至场景范围，并转换坐标和存储格式。Derived from ESA WorldCover 2021 v200, cropped and transformed to local coordinates.

## 扫描材质

以下 [Poly Haven](https://polyhaven.com/license) 资产按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 使用。重建时按需下载 1K 底色与粗糙度图。[文件清单](materials/AGENTS.md)列出取样比例与下载来源。

| 资产 | 作者 | 使用位置 |
| --- | --- | --- |
| [Cherry Veneer](https://polyhaven.com/a/cherry_veneer) | Jenelle van Heerden | 门扇 |
| [Grey Plaster 02](https://polyhaven.com/a/grey_plaster_02) | Rob Tuytel | 抹灰层 |
| [Smooth Concrete Floor](https://polyhaven.com/a/smooth_concrete_floor) | Dimitrios Savva | 铺地 |
| [Terrazzo Tiles](https://polyhaven.com/a/terrazzo_tiles) | Amal Kumar | 廊下 |

## 字体与场景参照

- [Noto Serif SC](https://fonts.google.com/noto/specimen/Noto+Serif+SC) 由 Google Fonts 提供。`docs/title.ttf` 为标题字子集，附 [SIL Open Font License 1.1](docs/OFL.txt)。
- 三维标牌读取构建者本机的中文字体。仓库不分发该系统字体。发布渲染或衍生模型时，请核对所用字体的条款。
- 场地中心、建筑比例和色卡参考校园实拍、航拍和地图资料。仓库不分发参照照片、原始航拍和正射底图。校名、标识与建筑上的文字仅用于复原场景。

## 展片处理

11 张原生渲染图使用 NR Media UI RTX40 运行库与 BlenDLSS 5 GPU 接口进行 DLSS 5 Natural ×1 后期处理。仓库不提供插件、驱动、运行库或模型权重。工具名称和商标归各自权利人。自行使用这些工具时，请遵守其适用条款。

## 展览参考

感谢 w1379 的 [Edinburgh Through the Lens 仓库](https://github.com/w1379/Edinburgh-Through-the-Lens)与[作品页](https://w1379.com/works/edinburgh/)。项目借鉴其摄影、全景与重建说明的编排，使用独立制作的场景与影像。
