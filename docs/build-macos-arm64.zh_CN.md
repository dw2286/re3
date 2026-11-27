# macOS Apple Silicon 构建

本分支适用于 GTA III，包含 Retina 全屏裁切修复、简体中文菜单、F10 帧数限制切换、第一人称鼠标灵敏度和独立的任务完成自动存档槽。运行需要 GTA III PC 版的原始游戏文件。

安装 Apple 命令行开发工具和 Homebrew 后，在仓库根目录执行：

```sh
brew install cmake ninja glfw openal-soft mpg123
git submodule update --init vendor/librw
sdk_root="$(xcrun --sdk macosx --show-sdk-path)"
openal_root="$(brew --prefix openal-soft)"
cmake -S . -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_OSX_ARCHITECTURES=arm64 \
  -DCMAKE_OSX_SYSROOT="$sdk_root" \
  -DCMAKE_CXX_FLAGS="-isystem $sdk_root/usr/include/c++/v1" \
  -DOPENAL_INCLUDE_DIR="$openal_root/include" \
  -DOPENAL_LIBRARY="$openal_root/lib/libopenal.dylib" \
  -DLIBRW_PLATFORM=GL3 -DLIBRW_GL3_GFXLIB=GLFW \
  -DRE3_AUDIO=OAL -DRE3_INSTALL=ON
cmake --build build
cmake --install build --prefix "$PWD/dist"
```

## 生成简体中文资源

需要 Python 3、Pillow、无名汉化组 Satori 1.0 补丁中的 `plugins/wm_lcchs/wm_lcchs.gxt`，以及支持简体中文的字体。已测试文泉驿正黑 `wqy-zenhei.ttc`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python utils/gxt/generate_chinese_assets.py \
  --chinese-gxt "/path/to/wm_lcchs.gxt" \
  --font "/path/to/wqy-zenhei.ttc" \
  --output-dir dist
```

脚本使用本地原始汉化文本生成 `TEXT/chinese.gxt`、`data/Chinese.dat` 和两张中文字库贴图，同时加入本分支的菜单翻译。原始汉化文本由无名汉化组制作。该组在 Satori 1.0 的《使用须知》中列出了完整制作名单和使用条款。

## 安装和运行

把 `dist` 里的内容复制到 GTA III 游戏文件所在目录。保留自己的 `data/main.scm`、游戏档案和存档。在游戏目录运行 `./re3`。在设置的语言菜单选择“简体中文”。已有 `re3.ini` 的玩家也可在 `[General]` 中设置 `Language=8`，然后重新启动。
