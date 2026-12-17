# Pixel Forge 离线像素工坊

用现代 Edge / Chromium 浏览器直接打开 [index.html](index.html)。它是独立单文件，不需要 Node、服务器、插件或联网。示例星灯已分成灯体和流光两个图层，按空格播放六帧。查看 [界面截图](preview.png)。

1. **新建**透明画布，或导入 PNG。新工程沿用原图尺寸；导入新图层只影响当前帧，左上对齐，超出部分裁掉。单张 PNG 当静帧处理，不自动拆条。上限 512×512，PNG 16 MiB。
2. **绘制**：B 画笔、E 橡皮、G 四邻域填充、I 吸取可见合成颜色、L 直线、R 空心矩形。右键擦除，按 Alt 临时吸色。支持鼠标和触控。颜色可输入 `#RRGGBB` 或 `#RRGGBBAA`。笔宽 1–8 px。Ctrl+Z / Ctrl+Y 撤销重做，最多 60 次或约 32 MiB 像素历史。缩放 1–64×，网格在 4× 以上可见。
3. **图层**：界面顶行是最上层。点圆点切换可见，名称、不透明度、顺序和显示状态作用于所有帧；“清此帧”只清当前层当前帧。空帧、复制、移动或删除帧对所有层同步操作。最多 32 层、128 帧、宽×高×帧×层合计不超过 4,194,304 像素。
4. **动画**：`[` / `]` 选帧，洋葱皮淡显上一帧；空格循环播放右侧预览，主画布仍停在所选帧。时长为每帧统一 10–60000 ms。
5. **保存工程**（Ctrl+S）下载 `.pf.json`，用“打开工程”恢复像素、图层、时间轴、调色板。无自动保存，关闭页面前确认下载成功。**导出 PNG** 只合成当前帧可见图层，不含网格和洋葱皮；**导出横条**从左到右合成全部帧，宽度最大 16384 px。
6. **Studio 配方** 下载 `.studio.json`。每个可见图层导出 `type=grid`、共享 `colors` 和逐帧 `frames_rows`，`.` 透明，顺序自下而上。配方供渲染器使用，不是可重新打开的工程。RGBA 半透明合成因浏览器预乘与 Pillow 取整可能有微小差异。请保留工程文件。

在技能根目录可用 [示例配方](demo.studio.json) 测试，浏览器输出见 [六帧 PNG](demo.png)：

```powershell
python forge/forge.py --studio editor/demo.studio.json --out art
```

## 离线测试（可选）

[测试脚本](test.mjs) 用 Node 内建模块启动本地无头浏览器，使用临时独立用户目录，在编辑器内检查绘图、图层、时间轴、撤销、工程及 PNG 往返等，不需要 npm 安装。默认使用 Windows Edge。指定路径并追加 `--screenshot` 可刷新界面截图和示例 PNG、配方。

```powershell
node editor/test.mjs
node editor/test.mjs 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' --screenshot
```
