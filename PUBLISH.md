# 把作品发布到 GitHub Pages

## 1. 准备独立仓库

有现成的 `Xiushan-Through-the-Lens.zip` 时，将其解压到原制作工作区之外的空目录。解压后第一层直接包含 `README.md`、`src/`、`docs/`、`materials/`、`survey/`、`manifests/` 和 `tools/`。保留点号开头的配置文件。

需要重新打包时，在独立发布目录运行 `python tools/check.py --zip`。生成的 `output/Xiushan-Through-the-Lens.zip` 只收录清单中的文件。新增源码先同步 `src/AGENTS.md`，新增资源同步 `tools/check.py`。解压后检查文件列表。

请勿直接公开原制作工作区及其 Git 历史。压缩包不含实拍、截图、正射底图、扫描贴图原件、制作版 `.blend`、运行库或本地仓库。公开版通过脚本重建，当前文件无需 Git LFS。

使用已有的独立 `main` 工作树时，首次提交应没有父提交。保留 `local` 和旧标签在本机。勿合并制作分支，勿推送所有分支、全部标签或仓库镜像。公开仓库只需要 `main`。如需公开提交，先检查 Git 作者名及邮箱是否适合公开。

## 2. 在本机检查

在解压后的目录运行 `python tools/check.py`。用浏览器打开 `docs/index.html`，切换大图，拖动两处全景，查看版权页。需要验证成模时，按 [Build](README.md#build) 下载材质并重建。下载的贴图仅供本机使用，打包时自动排除。

发布前核对[非商业许可](LICENSE.md)、[第三方署名](THIRD_PARTY.md)、地形与地类的衍生数据条件、字体、校园标识、参考影像与后期工具的输出使用条件。校方受让意愿不等于已转让。仅在双方书面确认后按协议更新权属说明。

## 3. 连接作品页

在 GitHub 新建一个空的项目仓库，名称建议为 `Xiushan-Through-the-Lens`。确定仓库地址后，将命令中的 `OWNER/REPO` 替换成你的 GitHub 用户名和仓库名。保留仓库名大小写。

```sh
python tools/check.py --pages OWNER/REPO
```

这一步只改中英文 README 顶部的展览入口，地址为 `https://OWNER.github.io/REPO/`。无需联网。使用自定义域名时可手动填写最终网址。网页在默认项目站上会自动识别 GitHub 源码地址。

## 4. 上传与启用 Pages

1. 暂存发布文件，运行 `python tools/check.py --index` 比对 Git 文件清单。确认首次提交无制作历史后，仅将 `main` 上传至空仓库。仓库根目录应能直接看到 `docs/index.html`。
2. 打开仓库 **Settings → Pages → Build and deployment**。
3. 在 **Source** 选择 **Deploy from a branch**，分支选 **main**，目录选 **/docs**，点击 **Save**。
4. 部署完成后用 **Visit site** 打开作品。核对顶部 GitHub 链接、手机首屏、版权页和两处全景。将作品网址填入仓库 **About → Website**。

站点资源全部采用相对路径。`docs/.nojekyll` 让 Pages 直接提供文件。更新展片或网站后，重新校验文件与指纹。

[GitHub Pages 发布源说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
