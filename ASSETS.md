# 数字人资产清单

本仓只装**二进制资产**（3D 形象、动作、缩略图），代码在
`hydrodyn-platform/frontend`（渲染）与 `hydrodyn-platform/backend`（形象目录）。
拆出来单独成仓的原因：模型总量已到 280 MB，全塞进前端仓会把一次克隆拖成几分钟，
而改一行 CSS 也要跟着拉一遍；资产又必须**能溯源、能复核许可**，混在代码仓里没人记得清。

## 先看这张表

分类标准是**能不能从文件本身证明**（`tools/probe_meta.py` 可当场重算）：

| 类别 | 含义 | 本仓有哪些 |
|---|---|---|
| **A 自研** | 我们做的，版权归我们 | `thumbs/*.png`（21 张渲染）、`preview/`（审阅页）、`tools/`（清单与索引生成器） |
| **B 第三方·原样分发** | 拿来的文件，一个字节没改（只改了文件名 / 解压） | `models/*.vrm` 21 款、`anim/*.vrma` 10 个（MIT）、`anim/sw/*.vrma` 27 个（Shapeweld） |
| **C 第三方·二开** | 基于第三方资产改过文件内容 | **本仓没有**。二次开发全在代码侧、运行期生效 → 见「C 二开」节 |
| **D 未接入** | 留档备查，产品不用、镜像不带 | `unused/`（2 个） |

一句话：**形象与动作都是第三方原样文件，我们没改过内容；我们的工作是 21 张缩略图、
一套审阅页，以及全部代码侧的渲染与调度。**（原先 3 条自制动作已按需求删除，
`tools/make_motion.py` 保留作脚手架，当前无产出。）

---

## 来源速查（一眼看完都是哪来的）

### 形象 21 款 · 四批

| 批次 | 本仓文件 | 上游出处 | 许可 | 文件内声明 |
|---|---|---|---|---|
| ① VRoid 官方样本（6 款） | `Sakurada_Fumiriya` `Sendagaya_Shibu` `Sendagaya_Shino` `Victoria_Rubin` `Vita` `Vivi` | [madjin/vrm-samples · vroid/beta](https://github.com/madjin/vrm-samples/tree/master/vroid/beta) | CC0（文件内） | `licenseName=CC0` · `Everyone` · 商用 Allow |
| ② 水手服（1 款） | `character_sailor` ← 上游 `VRM/sample.vrm` | [tk256ailab/vrm-viewer](https://github.com/tk256ailab/vrm-viewer) | MIT（仓库）+ CC0（文件内） | `CC0` · `Everyone` · 商用 Allow |
| ③ VRoid Hub（6 款） | `Madame_TIFF` `Elaina_updated` `Vivienne_updated` `model_14` `Saheka` `Savi_combat_uniform` | hub.vroid.com 各模型页（作者与判定见 `CANDIDATES.md`） | 企业商用 + 可再分发 + 可改（API 的 `vrm_meta`/`license`） | 逐项见 `MANIFEST.json` |
| ④ Microsoft Rocketbox（8 款） | `rocketbox-business-male-0{1,2,3,6}` `rocketbox-business-female-04` `rocketbox-female-adult-02` `rocketbox-male-adult-0{7,8}` | [microsoft/Microsoft-Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)（VRM 转换件取自 shapeweld） | **MIT**，`Copyright (c) 2020 Microsoft` | `licenseName=Other` + `otherLicenseUrl` 指向 Rocketbox 的 LICENSE.md |

### 动作 · 三批（共 43 个，全部进镜像）

| 批次 | 文件 | 许可 | 说明 |
|---|---|---|---|
| ① MIT 动作（10 个） | `anim/{Angry,Blush,Goodbye,Jump,LookAround,Relax,Sad,Sleepy,Surprised,Thinking}.vrma` | MIT（仓库） | VRMA 规范不带 license 字段，依据只有仓库许可 |
| ② Shapeweld（27 个） | `anim/sw/*.vrma`（不含下方 6 个派生） | 站点条款第 7 条（商用、不得转售动作本身） | 详见 `MOTIONS-SW.md`；⚠️ 上游疑为 Mixamo，血缘已在该文件写明 |
| ③ 派生变体（6 个） | `anim/sw/{WalkFix,WalkFixSide,WalkFixLite,WalkFixLiteSide,BackflipSide,RunFlipSide}.vrma` | 继承自来源动作（① / ②） | 由 `tools/derive_variants.py` 对原文件做骨骼旋转派生，未引入新素材；走路按逐帧量出的左右不对称偏移分别修正（左 +7° / 右 -3°），三个侧面变体 hips 绕 Y 转 -90° 面朝左（形象在右下角，朝左=朝画面中心） |

---

## ①② VRoid 官方样本 + 水手服（7 款，CC0）

全部 **VRM 0.x**、`licenseName = CC0`、`allowedUserName = Everyone`、
`commercialUssageName = Allow`。字段名里的 `Ussage` 是 VRM 0.x 规范的历史拼写，
不是笔误（`probe_meta.py` 照抄原名才读得到值）。

**CC0 依据两条，互不依赖**：

1. **文件内 `VRM.meta`** —— 随文件走、最硬的一条，`python tools/probe_meta.py` 直接打出来；
2. 上游 README 的 License 段（旁证）：把该目录样本分成"有条件使用"与 "CC0 license
   models"两组，原文 *"Copyright is waived, and there is no particular limit when using them"*。
   名单在上游 README 的截图里，**以第 1 条的字段值为准**。

⚠️ `madjin/vrm-samples` **没有 LICENSE 文件**（GitHub 显示 license: null）。CC0 不是
仓库级许可，而是每个模型文件内部的声明 —— 这也是为什么不拿"仓库许可"当依据。

**守恒核对**：6 个文件的字节数与上游目录逐一相等，文件名与文件内 `title` 一一对应，
说明本地就是上游原件、没被二次导出。

`character_sailor.vrm` 是唯一改了文件名的（上游 `sample.vrm` 不含任何信息），
字节数 18 013 268 与上游一致。

## ③ VRoid Hub（6 款）

走 VRoid Hub 公开 API 的 `character_model` → `latest_character_model_version`
读许可字段，判定标准是**企业商用 + 可再分发 + 可修改**三项全过：

| 本仓文件 | 作者 | 为什么收 |
|---|---|---|
| `Madame_TIFF` | TronSpectra | `commercialUsage=corporation`、`allowRedistribution=true`、`modification=allow…` |
| `Elaina_updated` | TronSpectra | 同上 |
| `Vivienne_updated` | TronSpectra | 同上 |
| `Saheka` | digital_K | 同上 |
| `Savi_combat_uniform` | 白い白米 | VRM 0.x：`corporate_commercial_use=allow`、`redistribution=allow`、`modification=allow` |
| `model_14` | 4tlaz | 同上，**`creditNotation=necessary` → 必须署名**，署名写在 `ai_avatars.py` 的 desc 里 |

**排除的 6 款**（记在 `CANDIDATES.md`）：3 款 `redistribution=disallow`（含 1 款连
modification 也 disallow）；2 款作者简介原文「無断転載、無許諾生成AI利用は禁止です」
—— 我们就是 AI 数字人，直接撞线，按侵权处理；1 款是与 updated 同角色的旧版。

入库靠 `tools/import_vroidhub.py`：白名单制，只认已审查通过的模型（按**文件字节数**
认领，不靠浏览器给的乱码文件名），不认识的 `.vrm` 一律拒收，并把 5 条排除项写进
`HUB_BLOCKED` —— 谁再把它拖进来会当场报错。

## ④ Microsoft Rocketbox（8 款，MIT）

**上游许可**：仓库 `LICENSE.md` 是标准 MIT，`Copyright (c) 2020 Microsoft`。
README 顶部就写着 *"Microsoft Rocketbox is now available with MIT license!"*，
并注明 2020-12 由受限许可**改为 MIT**。

**我们用的是什么文件**：不是原仓库的 FBX，而是 shapeweld 转好的 VRM 0.x（zip 里除
`.vrm` 外只有一份 MIT `LICENSE.md`，已存为 `LICENSE-Rocketbox.md`）。

**文件内声明**（`probe_meta.py` 可重算，8 个一致）：

```
title                 "Business Male 01" 等
author                "Microsoft Rocketbox"
licenseName           "Other"
otherLicenseUrl       https://github.com/microsoft/Microsoft-Rocketbox/blob/master/LICENSE.md
reference             "Microsoft Rocketbox avatar library, MIT License, Copyright (c) 2020
                       Microsoft. Converted to VRM 0.x by shapeweld.com; the original FBX
                       and textures are in the library's repository."
allowedUserName       "Everyone"
commercialUssageName  "Allow"
```

**`licenseName = "Other"` 在这里不等于"授权不可考"**：VRM 0.x 的枚举里没有"MIT"
这一项，MIT 只能走 `Other` + `otherLicenseUrl`。判据看的是后者指向的许可文本，
以及 `allowedUserName / commercialUssageName`。这与 `unused/avatar.vrm` 那个
"Other 且无处指向"的文件性质完全不同，别混为一谈。

**MIT 的合规动作**：MIT 要求「随副本保留版权与许可声明」，所以
`LICENSE-Rocketbox.md` **会一起进镜像**，落地在 `/assets/avatar/LICENSE-Rocketbox.md`，
公开可读 —— 这是许可要求，不是我们忘了收。仓里其它"判定分析"类文档（本文件、
`MOTIONS-SW.md`、`CANDIDATES.md`）则一律不进镜像（`anim/` 之外的位置不会被 COPY）。

**`preview/`（审阅页）同样不进镜像**：它是给人看形象与动作的静态页，自带一份 2 MB
的 three.js，镜像带上它等于把 vendor 和"哪些动作还没上线"一起送到浏览器可读路径。
用法见 `preview/README.md`（`python preview/serve.py`）。
`backend/Dockerfile` 有 `test ! -e .../preview` 反向断言，改动 COPY 范围会当场构建失败。

---

## 动作（43 个，全部进镜像）

### ① MIT 动作 10 个

**出处**：[tk256ailab/vrm-viewer · VRMA/](https://github.com/tk256ailab/vrm-viewer/tree/main/VRMA)，
文件名与本仓完全一致（上游 README 列为 "Eleven VRMA animation examples"），字节数逐一相等。
全部 `generator = UniGLTF-2.51.0`，sha256 **互不相同**（是不同动画，不是同一个文件复制多份）。
上游 11 个里 `Clapping`（鼓掌1）已按需求删除——它一轮拍得太快，改用 Shapeweld 的 `sw/Clap2`。

**许可**：仓库 **MIT**。VRMA 规范（`VRMC_vrm_animation`）**没有 license 字段**，导出
也不写 meta，所以文件本身不带任何许可声明，依据只有仓库许可。上游 README 的 License
段另有一句免责：*"This project is for demonstration purposes. Please ensure you have
appropriate rights for any VRM models and animations you use."* —— 作者随 MIT 仓发布了
这些素材，但不对使用者的权利作担保。

结论：**按 MIT 随产品分发（含私有化交付）站得住**。代码侧动作名是固定枚举，
替换时保持同名即可，不要删条目（缺一个会让状态机回落到 `LookAround`）。

### ② Shapeweld 动作 27 个

授权依据与上游血缘（疑为 Mixamo 转换）全部写在 **`MOTIONS-SW.md`**，不重复。
站点上 30 个免费动作**全在仓里**，这次全部并入 `anim/sw/` 接入平台。

> 更正一处早前的误记：此前写过"站点 30 个只拿到 26 个，缺 Backflip / RunFlip /
> SitDown / SittingIdle / Walk"——那 5 个其实一直在 `anim-vault/sw/` 里，只是没归并。
> 本次合并时逐个核对，确认 30 个齐全。

按需求删掉 3 条：`sw/Laugh`（大笑）、`sw/SitDown`（坐下）、`sw/SittingIdle`（坐姿待机）。

**默认待机为什么用 `sw/WeightShift`（原地换重心）**：原先的自制 `Waiting` 已按需求删除，
剩下两条候选都偏"死"——同形象同机位逐帧实测：

| | `sw/Idle` | `sw/WeightShift` |
|---|---|---|
| 动骨 / 姿态 | 19 / 22 | **48 / 29** |
| 右手全程位移 | **0.1 mm**（除手指外冻住） | 有持续重心转移 |
| 水平根位移 | 0.0001 m | 0.43 m（平台已压平，见下） |

`sw/Idle` 名字最像"待机"，但除了 19 根手指骨抖 9° 之外是静的，连播 20s 像人偶；
`sw/HappyIdle` 更活但语义是"开心"，严肃场景不稳重。所以默认取 `WeightShift`。

**水平根位移已在代码侧压平**：Mixamo 那批片段自带 root motion（`RunFlip` 1.81 m、
`Samba` 1.13 m、`Breakdance` 1.11 m），循环播放会让人在画面里走来走去再瞬移回起点。
`avatar3d.js` 的 `flattenRoot()` 把 hips 平移轨道的 **x/z 冻在首帧、y 原样保留**
（竖直要留着：`Jump` 起跳、`Bow` 前倾下蹲都靠它）。数值由
`tools/gen_preview_index.py` 算进 `preview/anim-index.json`。

**播放速率可调，不改代码**：`anim/tuning.json` 按动作名给 `timeScale`，平台与预览页
读同一份。当前只有 `sw/Clap2: 1.5`（原速一轮 4.96s 拍得太慢，1.5× → 3.3s）。
有自定速率的动作走 `crossFadeTo(..., warp=false)`——warp 会把 timeScale 插值回 1，
等于把调好的速度抹掉。

---

## D 未接入（不进镜像）

| 文件 | 来源 | 为什么不接入 |
|---|---|---|
| `unused/avatar.vrm` | `author = VRoidプロジェクト`，VRoid 官方公开示例 | `licenseName = Other` 且**无 `otherLicenseUrl`** —— 授权真的不可考，不得分发 |
| `unused/xbot.glb` | three.js 官方示例 Xbot（含 7 段动画） | 试做期验证 glTF 能否驱动，最终形态选 VRM |

---

## A 自研：缩略图 21 张

| 文件 | 说明 |
|---|---|
| `thumbs/{id}.png` | 400×400 透明底，按**同一构图**渲染：可见高 `1.85 m` / 视线 `0.925 m`、fov 28、在待机动作的 0 帧取正面（不是 T-pose —— 手臂垂下才与已发布的旧图同构）。生成方式：`_scratch/_thumbgen.js`（离屏 three-vrm 截图）。 |

取景参数是**从已发布的那几张反推的**（量 PNG 的 alpha bbox：脚贴底边、头顶在 y≈42
→ 可见高 1.85 m），不是旧注释里写的 1.45/1.12 —— 注释与图不符，以图为准。
21 张现在的高度占比都在 0.88~0.92，设置页里新旧卡片脸一样大。

版权归本项目，但它们**是对第三方形象的衍生渲染**，分发许可不高于所渲染的那款形象。
文件名与形象同名（`thumbs/Vita.png` ↔ `models/Vita.vrm`）—— 后端按 `id` 直接拼两个
路径，改一边就得改另一边。

---

## C 二开：我们做了什么、在哪

本仓**没有任何二次修改过的资产文件**。产品里看得见的"我们的东西"全在代码侧，
运行期生效，不动原始文件 —— 上游更新时可以直接替换、不用重做：

| 我们做的 | 位置 | 性质 |
|---|---|---|
| 中文形象名与推荐语（「商务男士 01」等 21 条） | `backend/app/ai_avatars.py` | 自研文案 |
| 形象目录、默认形象、历史 id 别名、可用性校验 | 同上 | 自研代码 |
| 21 张缩略图 | `_scratch/_thumbgen.js` → `thumbs/` | 自研渲染 |
| 动作生成器（当前无产出） | `tools/make_motion.py` | 自研 |
| VRoid Hub 准入白名单导入器 | `tools/import_vroidhub.py` | 自研 |
| **VRM 1.0 朝向归一**（转到面朝镜头） | `frontend/js/avatar3d.js` `init()` | 自研（**运行期**修正 loader 不处理的事） |
| 取景机位（半身 `vh=1.02` / 全身 `vh=2.02`，按可见高度反算距离） | 同上 `SHOTS` | 自研 |
| 脚底接触阴影、主光位置、ACES tone mapping | 同上 | 自研 |
| 上身偏航限幅 `DAMP`（把环顾动作的 90° 拧头压到 25° 左右） | 同上 | 二开（**运行期**修正第三方动作） |
| 动作调度（待机/倾听/应答/思考/出错 5 秒回落） | 同上 | 自研 |
| **待机轮换**（非对话时「静 20s → 随机动作 10s」交替） | 同上 `IDLE_CYCLE` | 自研 |
| **水平根位移压平** `flattenRoot()`（x/z 冻首帧、y 保留） | 同上 | 二开（**运行期**修正第三方动作的 root motion） |
| 唇形驱动（TTS 包络 → 5 个元音口型混合）、眨眼节奏 | 同上 | 自研 |

换句话说：**B 类资产是素材，A/C 是我们的作品。** 上游形象换了，这些工作照旧有效。

---

## 复核与维护

```bash
python tools/probe_meta.py          # 人读：每个文件的许可 / 标题 / 大小
python tools/probe_meta.py --json   # 机读：全量事实表（含 sha256），写进 MANIFEST.json
```

`MANIFEST.json` 是**事实快照**（文件、字节数、sha256、文件内声明的许可），随时可重算；
本文件是人写的说明。两者冲突时以 `MANIFEST.json` + 脚本重算结果为准。

### 加新形象的口径（别为了"多"而破例）

1. 必须 VRM（0.x / 1.0 都行）。判据看**文件内**声明，不是仓库 README：
   - VRM 0.x：`allowedUserName = Everyone` + `commercialUssageName = Allow`，
     且 `licenseName` 为 CC0 / CC-BY，**或** `licenseName = Other` 且
     `otherLicenseUrl` 指向一份可读的宽松许可（Rocketbox 就是这种）；
   - VRM 1.0：`commercialUsage` 允许 + `allowRedistribution = true` +
     `modification` 允许。
2. 元数据读不出来、或 `Other` 且无处指向的**一律不采用**（`unused/avatar.vrm` 是反面例子）；
3. **文件名用上游原名**：一条 URL 就能回查出处，也免得上游更新时对不上号；
4. 落 `models/` 后必须补一张同名 `thumbs/` 缩略图，并跑一次 `probe_meta.py`，
   让新条目进 `MANIFEST.json`；
5. 在 `backend/app/ai_avatars.py` 加中文名与推荐语（`id` = 文件名去扩展名），
   否则平台侧不显示；
6. 需要署名的（如 `model_14` 的 `creditNotation=necessary`）**必须**在中文描述里
   带上作者，别只记在这里。
