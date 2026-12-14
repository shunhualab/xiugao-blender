# 秀山高级中学 · Xiushan Through the Lens

**简体中文** · [English](README.en.md)　|　[展览入口](docs/index.html) · [制作手记](docs/process.md) · [重建工程](#build) · [版权声明](LICENSE.md)

**仅限非商业使用。** 未经相应权利人另行书面许可，任何个人或机构不得商用本许可覆盖的内容。作者希望最终将可转让的著作财产权交由学校持有，转让以双方书面协议为准。

[![从南望去，图书馆、卓越楼、体育场与梅江依次展开](docs/gallery/A09.webp)](docs/gallery/A09.webp)

*A09　从南望去　·　112 m　·　29 mm　·　[3840 × 2160](docs/gallery/A09.webp)*

站在南门，先看到一圈弧形的屋顶。升到树梢上方，教学楼之间露出五座院落。再向北，跑道的弯道和梅江的河湾出现在同一幅画面里。

这是重庆市秀山高级中学校的一次独立三维复原。用 Python 在 Blender 中搭建这座校园，再用 Cycles 拍摄七幅 4K 航拍和两处地面全景。

下载并解压仓库，用浏览器打开 `docs/index.html` 即可离线观展。在 GitHub 文件页点击 HTML 链接会看到源码。

## 航拍摄影

| [![南门及迎宾广场](docs/gallery/A32.webp)](docs/gallery/A32.webp) | [![教学区垂直俯拍](docs/gallery/A26.webp)](docs/gallery/A26.webp) |
| --- | --- |
| **A32　校门以内**　72 m · 32 mm | **A26　五座院落**　240 m · 24 mm |
| [![东翼光伏屋面](docs/gallery/A30.webp)](docs/gallery/A30.webp) | [![运动场与穹顶](docs/gallery/A29.webp)](docs/gallery/A29.webp) |
| **A30　屋顶的光**　80 m · 34 mm | **A29　看台与穹顶**　108 m · 29 mm |
| [![逆光中的卓越楼](docs/gallery/A04.webp)](docs/gallery/A04.webp) | [![山谷与江岸](docs/gallery/A17.webp)](docs/gallery/A17.webp) |
| **A04　楼前逆光**　54 m · 33 mm | **A17　梅江转弯处**　215 m · 24 mm |

点击图片查看大图。高度相对中心雕塑地面，焦距对应 36 mm 宽的虚拟传感器。[选片清单](manifests/selection.json)

七幅航拍与两幅全景封面均为原生 3840 × 2160。两幅经纬全景为原生 8192 × 4096。11 张图的 Cycles 采样上限均为 96，经摄影调色，再通过 BlenDLSS 5 GPU 接口调用 NR Media UI RTX40 运行库，应用 DLSS 5 Natural ×1。全景分块处理并融合重叠区。[全景清单](manifests/panoramas.json)

## 回到地面

| [![教学楼内院](docs/gallery/court-preview.webp)](docs/gallery/court.webp) | [![雕塑广场](docs/gallery/square-preview.webp)](docs/gallery/square.webp) |
| --- | --- |
| **01　教学楼内院** | **02　雕塑广场** |

点击图片打开 8192 × 4096 经纬图。在展览中拖动环视，用滚轮或加减键缩放，按 `Home` 回正，按 `Esc` 退出。

<a id="build"></a>

## 重建工程

使用 Blender 5.3.1 和 Python 3.13 测试。启动脚本只用 Python 标准库。场景代码用 Blender 自带的 Python 和 NumPy。首次运行 `materials` 联网下载并校验八张 CC0 贴图。也可按[清单](materials/AGENTS.md)手动准备。之后可离线重建。展片的 GPU 后期独立于重建过程。

在仓库根目录运行。将 `blender` 加入 `PATH`，或将 `BLENDER` 指向可执行文件。中文标牌默认读取 Windows 的 `C:/Windows/Fonts/simhei.ttf`。其他环境用 `XIUSHAN_FONT` 指向有权使用的中文 TTF。字体在构建时转成网格。

```sh
python tools/check.py
python tools/build.py materials
python tools/build.py build
python tools/build.py preview --view 9
```

`build` 生成 `output/Xiushan.blend`，随后启动第二个 Blender 进程复开检查。重复构建会覆盖同名工程，手工修改前请另存。`preview` 输出 `output/A09.png`，可选机位 1–32。默认使用 CPU，支持 OptiX 时可加 `--gpu`。

```sh
python tools/build.py check
python tools/build.py panorama
```

`check` 复核 34 项场地、10 张内嵌贴图和航拍机位。`panorama` 输出两幅 8K 原图 `output/court.png`、`output/square.png`。支持 OptiX 时可加 `--gpu`。预览和全景都不会覆盖展览文件。

| 目录 | 内容 |
| --- | --- |
| [src](src/AGENTS.md) | [场景入口](src/campus.py)、几何、材质、光照及[相机](src/airframes.py) |
| [survey](survey/AGENTS.md) | 场地中心、色卡、相对高程和地类 |
| [materials](materials/AGENTS.md) | 四套扫描材质的下载清单，仓库不含建模图片 |
| [manifests](manifests/selection.json) | 展片顺序与相机参数 |
| [docs](docs/index.html) | 可直接打开的静态展览与媒体 |
| [tools](tools/AGENTS.md) | 重建、检查与打包命令 |

## 复原范围与署名

展片取自制作版。公开版沿用楼体、材质和镜头，以程序化绿量替代正射影像取样。树位、林下阴影与展片有差异。远景楼群、人物、车辆和季相均为推定。作品不代表校方，也不作为测绘依据。

展览编排参考 w1379 的 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens)。[第三方素材与权利说明](THIRD_PARTY.md) · [发布到 GitHub Pages](PUBLISH.md)
