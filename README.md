# FH2 CHS：《极限竞速：地平线 2》简体中文

让 PC 版（Azimuth）**《极限竞速：地平线 2》**和**《极限竞速：地平线 2 速度与激情》**显示简体中文。

游戏本身只有繁体中文。本模组换上一套新的中文字体，把繁体字直接画成对应的简体字，例如「體」显示为「体」，「車」显示为「车」。

- 游戏自带的中文会显示为简体。
- 其他模组的繁体中文，只要使用游戏的中文字体，也会一起变成简体。
- 不修改游戏原文件，删除模组即可还原。
- 不影响其他语言。

已在《地平线 2》和《地平线 2 速度与激情》中测试。遇到问题欢迎在 [Issues](../../issues) 反馈。

## 安装

需要 Azimuth 1.0.1 或更高版本。

1. 从 [Releases](../../releases) 下载 `FH2CHS-v*.zip`。
2. 关闭游戏，把压缩包解压到 `azimuth.exe` 所在的文件夹：

   ```
   DWrite.dll               FH2 Mod Platform（模组平台）
   fh2-mods\FH2CHS.dll      用于《地平线 2》
   fh2ff-mods\FH2CHS.dll    用于《地平线 2 速度与激情》
   ```

   如果已经装有更新版本的模组平台，请保留你自己的 `DWrite.dll`，不要覆盖。
3. 启动游戏，把游戏语言设为**繁体中文**。

系统区域设为中国大陆时，游戏默认显示英文，所以第 3 步不能省略。

## 卸载

删除 `fh2-mods` 和 `fh2ff-mods` 里的 `FH2CHS.dll`。

删除后**第一次启动游戏时仍会显示简体**，这是正常的：模组平台要在游戏启动一会儿之后才清理字体文件，而那时游戏已经读取了字体。再重启一次游戏，就会恢复繁体。

如果没有安装其他模组，也可以一并删除 `DWrite.dll`。

## 常见问题

**还是显示英文？**
请确认游戏语言已设为繁体中文。

**还是显示繁体？**
打开 `fh2-mods\platform.log`（速度与激情版是 `fh2ff-mods\platform.log`），搜索 `FH2 CHS`。日志会写明字体是否已替换；如果没有，也会写明原因。

**为什么用词还是台湾的习惯？**
本模组只改变字形，不改变文字内容，所以译名和用词仍与游戏的繁体中文版一致。

**为什么有个别字不对？**
有些繁体字对应不止一个简体字，而字体只能选一个。例如「著」一律显示为「着」，因此「著名」会显示成「着名」。

**为什么其他模组里有些字显示为方框？**
字体收录的字与游戏原来的中文字体完全相同，原来没有的字仍然无法显示。

## 自行编译

需要 CMake、Ninja 和 [llvm-mingw](https://github.com/mstorsjo/llvm-mingw)，并确保它们都在 `PATH` 中。

```bash
git clone --recursive https://github.com/qiangqiang101/FH2-ChineseSimplified.git
cd FH2-ChineseSimplified
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$PWD/platform/cmake/mingw-w64-x86_64.cmake"
cmake --build build --target fh2chs fh2mod_platform
```

编译结果是 `build/FH2CHS.dll` 和 `build/platform/DWrite.dll`。

### 翻译

模组在 MODS 页面上的说明会跟随游戏语言显示，译文在 [`l10n`](l10n) 里，每种语言一个 PO 文件。修改译文后运行：

```bash
python platform/tools/l10n/extract.py --domain FH2CHS src
python platform/tools/l10n/po2inc.py src/chs_l10n.inc chs_translations l10n/*.po
```

`zh_Hant.po` 必须用繁体字书写，并且只能用游戏字体里已有的字，显示时会自动变成简体。

### 重新生成字体

`res` 里已有生成好的字体，一般不需要这一步。如需更换字体或调整字重，请准备好游戏文件和 [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc)，然后运行：

```bash
pip install fonttools shapely mapbox_earcut numpy opencc-python-reimplemented
python tools/make_chs_font.py "<地平线 2 的文件夹>" NotoSansSC.ttf res/fh2.vfont
python tools/make_chs_font.py "<速度与激情版的文件夹>" NotoSansSC.ttf res/ff.vfont
```

游戏文件夹是指包含 `Mount` 的那个文件夹。

## 致谢与许可

- [FH2 Mod Platform](https://github.com/Trinculo54/fh2-mod-platform)：模组平台。
- [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC)：汉字字形来源，采用 [SIL Open Font License 1.1](res/NotoSansSC-OFL.txt)。
- [OpenCC](https://github.com/BYVoid/OpenCC)：繁简对照数据。

模组代码的许可见 [LICENSE](LICENSE)。字体中的拉丁字母、数字和符号来自游戏原字体，版权归原权利人所有，不在上述许可范围内。

本项目与 Microsoft、Xbox Game Studios、Playground Games 和 Turn 10 Studios 无关。
