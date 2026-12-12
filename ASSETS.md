# 数字人资产清单

本仓只装**二进制资产**（3D 形象、动作、缩略图），代码在
`hydrodyn-platform/frontend`（渲染）与 `hydrodyn-platform/backend`（形象目录）。
拆出来单独成仓的原因：66 MB 的模型把前端仓克隆拖成几分钟，而改一行 CSS 就
要拉十几个 MB；资产又必须**能溯源、能复核许可**，混在代码仓里没人记得清。

## 先看这张表

按「谁做的」分三类，判断标准是**能不能从文件本身证明**（`tools/probe_meta.py`
可当场重算）：

| 类别 | 含义 | 本仓有哪些 |
|---|---|---|
| **A 自研** | 我们做的，版权归我们 | `thumbs/*.png`（7 张缩略图，我们自己渲染生成） |
| **B 第三方·原样分发** | 拿来的文件一个字节都没改 | `models/*.vrm`（7 款形象）、`anim/*.vrma`（11 个动作） |
| **C 第三方·二开** | 基于第三方资产改造过（文件内容变了） | **本仓没有**。二次开发都在代码侧、运行期生效，不改文件 → 见下节 |
| **D 未接入** | 留在仓里备查，产品不用 | `unused/avatar.vrm`、`unused/xbot.glb` |

一句话：**形象与动作是第三方原样文件，我们没改过一个字节；我们的工作全在
代码侧（中文命名、缩略图构图、取景机位、动作调度、偏航限幅、唇形驱动）。**

---

## A 自研：缩略图（7 张）

| 文件 | 说明 |
|---|---|
| `thumbs/{id}.png` | 7 张 400×400 透明底预览图，按**同一构图**渲染：`SHOT = { vh: 1.90, eye: 0.88 }`、`mixer.setTime(0.2)` 取正面、统一全身档。生成方式见 `hydrodyn-platform/_scratch/_thumbs.js`（离屏 three-vrm 截图）。 |

版权归本项目。但它们**是对第三方形象（B 类）的衍生渲染**，商用分发时许可
不高于所渲染的那款形象（本质仍受 B 类约束，只是多了一层我们的劳动）。

---

## B 第三方·原样分发（形象 7 款）

全部是 **VRM 0.x**、`licenseName = CC0`、`allowedUserName = Everyone`、
`commercialUssageName = Allow`。字段名里的 `Ussage` 是 VRM 0.x 规范的历史拼写，
不是笔误。

| 文件 | 文件内标题 | 文件内作者 | 许可（文件内声明） | 大小 |
|---|---|---|---|---|
| `models/character.vrm` | Sakurada Fumiriya | （空） | CC0 · Everyone · 商用 Allow | 18.4 MB |
| `models/character_sailor.vrm` | おんなのこ１ロング | （空） | CC0 · Everyone · 商用 Allow | 17.2 MB |
| `models/shibu.vrm` | Sendagaya Shibu | （空） | CC0 · Everyone · 商用 Allow | 16.3 MB |
| `models/shino.vrm` | Sendagaya Shino | （空） | CC0 · Everyone · 商用 Allow | 14.4 MB |
| `models/victoria.vrm` | Victoria Rubin | （空） | CC0 · Everyone · 商用 Allow | 14.8 MB |
| `models/vita.vrm` | Vita | （空） | CC0 · Everyone · 商用 Allow | 13.7 MB |
| `models/vivi.vrm` | Vivi | （空） | CC0 · Everyone · 商用 Allow | 17.3 MB |

**怎么来的**：迁移自本机既有的数字人探索工程（DGX 上的 `digital-human` 服务
资产目录），据用户说明是收集来的 VRoid 公开 CC0 模型。

**CC0 意味着什么**：作者放弃著作权，可商用、可改、可再分发、无需署名。
`allowedUserName = Everyone` 是 VRM 0.x 对"允许谁使用"的选项，`Everyone`
即不限对象。所以这 7 款可以直接随产品分发。

⚠️ **待补**：`author` 字段为空，文件里没有留下作者名与上游链接。CC0 不要求
署名，所以**不影响商用**；但如果要写致谢、或日后要证明来源，需要按标题回查
上游发布页并补进本表。`models/character_sailor.vrm` 的标题是日文，最可能来自
BOOTH / VRoid Hub 的 CC0 作品集。

## B 第三方·原样分发（动作 11 个）

| 文件 | 动作语义（产品内用途） | 大小 |
|---|---|---|
| `anim/LookAround.vrma` | 待机：环顾四周（默认循环） | 118 KB |
| `anim/Relax.vrma` | 放松 | 118 KB |
| `anim/Thinking.vrma` | 倾听 / 思考 | 118 KB |
| `anim/Clapping.vrma` | 应答 / 完成 | 118 KB |
| `anim/Goodbye.vrma` | 结束对话 | 118 KB |
| `anim/Blush.vrma` | 表情：害羞 | 118 KB |
| `anim/Angry.vrma` | 表情：生气 | 118 KB |
| `anim/Sad.vrma` | 表情：失落（错误态） | 118 KB |
| `anim/Surprised.vrma` | 表情：惊讶 | 118 KB |
| `anim/Sleepy.vrma` | 表情：困倦 | 118 KB |
| `anim/Jump.vrma` | 动作：跳 | 118 KB |

全部 `generator = UniGLTF-2.51.0`（VRoid Studio 导出的特征），11 个文件的
sha256 **互不相同**（是 11 段不同动画，不是同一个文件复制 11 份）。

🔴 **这里的许可没有文件内声明**：VRMA 规范（`VRMC_vrm_animation`）**没有
license 字段**，导出时也不写 meta。所以"这 11 个动作能商用"目前**没有任何
文件证据**，只能按来源判断。这是本仓唯一一处需要在对外交付前落实的许可风险：

- 如果是我们自己用 VRoid Studio / Blender 摆的，那版权归我们 → 请补一句
  制作说明，本表升级为 A 类；
- 如果是从某个动作包拿的，必须补上游名称 + 许可 + 获取链接，确认允许商用
  与再分发。

在此之前，对外分发时按"来源不明"处理：**可以随私有化部署交付给已授权客户，
不宜作为开源示例仓的一部分公开发布。**

## D 未接入（2 个，仅留档）

| 文件 | 来源 | 许可 | 为什么不接入 |
|---|---|---|---|
| `unused/avatar.vrm` | 文件内 `author = VRoidプロジェクト`，VRoid 官方公开示例模型 | 文件内 `licenseName = **Other**`（**不是 CC0**） | 旧版本残留，产品已改用 `models/` 下 7 款。⚠️ 许可为 Other、非 CC0，**不得随产品分发**，留着只为对照旧效果。 |
| `unused/xbot.glb` | `generator = Khronos glTF Blender I/O v1.0.5`，three.js 官方示例模型 Xbot（含 idle / agree / run / sad_pose / walk / sneak_pose / headShake 7 段动画） | 跟随 three.js 示例资产（MIT 仓库内的模型资产，商用前需按其说明复核） | 试做阶段验证 glTF 角色能否驱动，最终形态选了 VRM，未接入。 |

---

## C 二开：我们做了什么、在哪

本仓**没有任何二次修改过的资产文件**。产品里看得见的"我们的东西"全在代码侧，
运行期生效，不动原始文件 —— 这样上游更新时可以直接替换、不用重做：

| 我们做的 | 位置 | 性质 |
|---|---|---|
| 中文形象名与推荐语（「银发短发少女」等） | `backend/app/ai_avatars.py` | 自研文案 |
| 形象目录、默认形象、可用性校验 | 同上 | 自研代码 |
| 缩略图生成（统一全身构图） | `_scratch/_thumbs.js` | 自研渲染（产物即 `thumbs/`） |
| 取景机位（半身 `vh=1.02` / 全身 `vh=2.02`，按可见高度反算距离） | `frontend/js/avatar3d.js` `SHOTS` | 自研 |
| 脚底接触阴影、主光位置、ACES tone mapping | 同上 | 自研 |
| 上身偏航限幅 `DAMP`（把环顾动作的 90° 拧头压到 25° 左右） | 同上 | 二开（**运行期**修正第三方动作） |
| 动作调度（待机/倾听/应答/结束，出错态 5 秒回落） | 同上 | 自研 |
| 唇形驱动（TTS 包络 → 5 个元音口型混合） | 同上 | 自研 |
| 眨眼节奏 | 同上 | 自研 |

换句话说：**B 类资产是"素材"，A/C 是"我们的作品"。** 上游形象换了，
我们的这些工作照旧有效。

---

## 复核与维护

```bash
python tools/probe_meta.py          # 人读：每个文件的许可 / 标题 / 大小
python tools/probe_meta.py --json   # 机读：全量事实表（含 sha256），写进 MANIFEST.json
```

`MANIFEST.json` 是**事实快照**（文件、字节数、sha256、文件内声明的许可），
可以随时重算；本文件是人写的**说明**。两者冲突时以 `MANIFEST.json` + 脚本
重算结果为准 —— 说明可能忘了更新，字节数和哈希不会。

加新形象的口径（别为了"多"而破例）：

1. 必须 VRM（0.x / 1.0 都行），且文件内 `licenseName` 为 CC0 或 CC-BY，
   `commercialUssageName = Allow`（1.0 则是 `commercialUsage` 允许 +
   `allowRedistribution` 允许 + `modification` 允许）；
2. 元数据读不出来（VRM 扩展缺失 / glTF JSON 损坏）的**不采用** ——
   `unused/avatar.vrm` 就是这类反面例子，许可写着 Other，谁也不敢用；
3. 加进 `models/` 后必须补一张 `thumbs/` 缩略图并跑一次 `probe_meta.py`，
   让新条目出现在 `MANIFEST.json` 里；
4. 在 `backend/app/ai_avatars.py` 里加中文名与推荐语，否则平台侧不显示。
