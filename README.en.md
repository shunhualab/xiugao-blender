# Xiushan Through the Lens

[简体中文](README.md) · **English**　|　[Exhibition](docs/index.html) · [Making of](docs/process.md) · [Build](#build) · [License](LICENSE.md)

**Non-commercial use only.** Commercial use of original material requires prior written permission. The author wishes to transfer eligible economic rights to the school under a separate written agreement. This notice does not transfer rights.

[![Looking north over the library, the stadium and the Meijiang River](docs/gallery/A09.webp)](docs/gallery/A09.webp)

*A09　Looking North from the South　·　112 m　·　29 mm　·　[3840 × 2160](docs/gallery/A09.webp)*

From the south gate, the first thing you see is the curved roof of the library. Above the trees, five courtyards come into view. A little higher, the curve of the track echoes the bend of the Meijiang River behind the stands.

An independent 3D reconstruction of Xiushan Senior High School in Chongqing, China. Python scripts build the campus in Blender. Cycles renders seven 4K aerial stills and two ground-level panoramas.

Download and extract the repository, then open `docs/index.html` in a browser to explore offline. GitHub's file viewer displays the HTML source.

## Aerial stills

| [![The entrance plaza](docs/gallery/A32.webp)](docs/gallery/A32.webp) | [![Overhead view of the classrooms](docs/gallery/A26.webp)](docs/gallery/A26.webp) |
| --- | --- |
| **A32　South Gate** · 72 m · 32 mm | **A26　Five Courtyards** · 240 m · 24 mm |
| [![Solar panels on the east wing](docs/gallery/A30.webp)](docs/gallery/A30.webp) | [![The running track](docs/gallery/A29.webp)](docs/gallery/A29.webp) |
| **A30　Light on the Roofs** · 80 m · 34 mm | **A29　Stadium & Dome** · 108 m · 29 mm |
| [![The curved facade in backlight](docs/gallery/A04.webp)](docs/gallery/A04.webp) | [![The river valley](docs/gallery/A17.webp)](docs/gallery/A17.webp) |
| **A04　Against the Light** · 54 m · 33 mm | **A17　The Bend in the River** · 215 m · 24 mm |

Open any still at full resolution. Heights use the base of the central sculpture as zero. The virtual sensor is 36 mm wide. [Shot list](manifests/selection.json)

The seven aerial views and two ground-level covers were rendered at 3840 × 2160. Both panoramas were rendered at 8192 × 4096. All eleven renders used a 96-sample Cycles limit, photographic grading and one DLSS 5 Natural pass via the BlenDLSS 5 GPU interface and the NR Media UI RTX40 runtime. Panoramas were processed in overlapping tiles and blended at the edges. [Panorama manifest](manifests/panoramas.json)

## On the ground

| [![Courtyard](docs/gallery/court-preview.webp)](docs/gallery/court.webp) | [![Sculpture Plaza](docs/gallery/square-preview.webp)](docs/gallery/square.webp) |
| --- | --- |
| **01　Courtyard** | **02　Sculpture Plaza** |

Open an 8192 × 4096 equirectangular image above. In the exhibition, drag or use the arrow keys to look around. Scroll or press `+` and `-` to zoom, `Home` to reset and `Esc` to close.

## Build

Tested with Blender 5.3.1 and Python 3.13. The launcher uses the standard library. The scene uses Blender's bundled Python and NumPy. Run `materials` once to download and check eight CC0 textures or supply the [listed files](materials/AGENTS.md) manually. Subsequent builds run offline. Exhibition post-processing is separate.

Run these commands at the repository root. Put `blender` on `PATH` or set `BLENDER` to its executable. Signs use `C:/Windows/Fonts/simhei.ttf` by default. On other systems set `XIUSHAN_FONT` to a Chinese TTF you have permission to use. The builder converts lettering to meshes.

```sh
python tools/check.py
python tools/build.py materials
python tools/build.py build
python tools/build.py preview --view 9
```

`build` writes `output/Xiushan.blend` and reopens it in a separate Blender process for validation. Save edits under a different name before rebuilding. `preview` renders `output/A09.png`. Choose views 1–32. Rendering uses the CPU by default. Add `--gpu` for NVIDIA OptiX.

```sh
python tools/build.py check
python tools/build.py panorama
```

`check` verifies 34 sites, 10 packed images and the aerial cameras. `panorama` writes `output/court.png` and `output/square.png`. The exhibition files stay intact.

| Directory | Contents |
| --- | --- |
| [src](src/AGENTS.md) | [Scene assembly](src/campus.py), geometry, materials, light and [cameras](src/airframes.py) |
| [survey](survey/AGENTS.md) | Site centers, palette, elevation and land cover |
| [materials](materials/AGENTS.md) | Download list for four scanned surfaces |
| [manifests](manifests/selection.json) | Image order and camera data |
| [docs](docs/index.html) | Static exhibition and media |
| [tools](tools/AGENTS.md) | Build, validation and packaging tools |

## Scope and credits

The exhibition uses renders from the production scene. The public build retains its buildings, materials and cameras. Procedural planting density replaces sampling from the orthophoto, so trees and shadows differ. Distant buildings, people, vehicles and seasonal colors are interpretations. This independent work has no official school affiliation or surveying purpose.

Exhibition format inspired by w1379's [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens). [Credits and rights](THIRD_PARTY.md) · [Publishing guide](PUBLISH.md)
