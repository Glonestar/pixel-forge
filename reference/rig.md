# 侧视分层骨骼 · Rig

[动作分解图](../examples/rig/poses.png) · [完整 JSON（含自定义两骨机械臂）](../templates/rig/showcase.json) · [渲染模块](../forge/pf_rig.py) · [单测](../tests/test_rig.py)

```powershell
& $py "$skill/forge/forge.py" --studio "$skill/templates/rig/showcase.json" --out art/rig
& $py "$skill/tests/test_rig.py"
```

## 快速使用

```json
{"name":"trail","size":[320,180],"world":"forest","frames":12,"ms":80,
 "layers":[{"type":"rig","preset":"mounted","action":"walk","size":[108,112],
            "anchor":"feet","at":[157,159],"colors":{"cloth":"#6f386e","trim":"#cc6978"}}]}
```

`render(layer,size,seed,t,base)` 只返回角色局部 RGBA。`size` 默认取外层画布；若放到大背景，建议始终写层内 `size`。角色保持原生像素，画布变大会增加留白而非放大。图层 `flip`、`at`、`anchor`、`motion` 由 Studio 统一应用。预设朝右，`action` 选 `walk`（默认）或 `idle`；相位置于 [0,1)，同一姿态不因种子变化。内置步行是原地循环，水平移动由游戏或图层另加；脚下默认预留 2px，精确落地可把 `anchor` 改为下表值。

|preset|局部尺寸|落地锚点|建议步行帧数|可替换部件 ID|
|---|---|---|---|---|
|human|64×72|32,70|8|head / torso / cape / ribbon / arm1 / arm1_forearm / arm1_hand / leg1 / leg1_boot|
|quadruped|104×76|52,74|12|back / neck / horse_head / tail / fore1 / fore1_shin / fore1_hoof / hind1|
|mounted|108×112|54,110|12|上述各件及 reins；骑手髋骨绑定马背，缰绳由手和马笼头连接|

四肢 0 为远侧、1 为近侧。`colors` 可覆盖 `ink,cloth,trim,edge,boot,leather,gold,skin,hair,scarf,mane,coat,chest,sock` 等色板项。`parts` 按 ID 替换整件，不改变骨架；`null` 隐藏，不影响子节点。例如 `"parts":{"head":{"file":"hood.png","pivot":[14,19]},"cape":null}`。PNG 相对输入配方路径，单边 ≤1024。`pivot` 是图片在骨根的位置；最近邻旋转，需保证图像朝向与骨局部轴一致。

## 自定义骨架

用 `bones` 替代 `preset`。节点数量 1–256；`id` 唯一，`parent` 可选，列表无父序限制。先解姿态再按 `z` 从小到大绘制，相同深度保持声明顺序。没有皮肤网格插值、碰撞或物理模拟。

- 根骨的 `offset:[x,y]` 是局部画布坐标；子骨默认接父末端，`joint:"start"` 接起点，偏移跟父轴旋转。`length` 默认 0。骨局部 +X 朝右，屏幕 +Y 向下；`angle` **顺时针度数**，继承父角，`absolute:true` 切换为绝对角（偏移仍随父轴）。
- `angle:[-12,8,14]` 与 `offset:[[0,0],[0,-2]]` 依时长等分，线性插值回首，角度直接按数值插值。绘制前才舍入像素，避免父级累计误差。
- `ik:{"child":"shin","bend":-1,"target":[[12,43],[24,41]]}` 放在第一节。两节长度必须为正；第二节必须直接挂在第一节末端，不写 offset；相邻 IK 对不可共用骨。目标为**局部画布绝对坐标**，支持固定值或关键帧。`bend` 为 1 或 -1，代表从目标方向顺或逆时针折肘。超出可达半径会夹到最近边界，不伸长；IK 覆盖两根骨的角度。
- 每骨 `part` 使用 PNG 或 `ops`；可组合，先画 PNG。每条按 `[笔刷,颜色,参数...]`，颜色用色板键或十六进制。`["dot","ink",x,y]`、`["disc","gold",x,y,半径]`、`["line","cloth",线宽,x0,y0,x1,y1,...]`、`["poly","#ff6b72",x0,y0,x1,y1,x2,y2,...]`。坐标相对骨根，跟随骨旋转。注意这与 Studio 普通 `paint` 的参数顺序不同。
- 检查两端关键姿势、步态反相、关节缝隙、蹄底边距与切换时是否裁边；小尺寸肢体建议在连接处叠 1–2px。角色定制后需按实际画布重新验证。
