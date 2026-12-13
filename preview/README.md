# 资产预览页

审阅用：把仓里的**形象**和**动作**在一个页面里放出来看，不用先装平台、不用连后端。

```bash
cd avatar-assets
python preview/serve.py          # http://127.0.0.1:8800/preview/index.html
```

打开后左栏两个页签：

- **形象** —— 21 款，缩略图取自 `thumbs/`，点一个就换成 3D；右上面板直接显示
  文件内的许可字段（`licenseName` / `allowedUserName` / `commercialUssageName` /
  `allowRedistribution` / `otherLicenseUrl`），不用再翻 `MANIFEST.json`。
- **动作** —— 37 条，分两组：`anim/` 是 tk256ailab 的 MIT 那批（10 条）、
  `anim/sw/` 是 shapeweld 那批（27 条），两组都进镜像。点一条就播，可拖进度、调速度、
  连播、开骨骼标注。默认播的就是平台上的待机（`sw/WeightShift`），一进页面即产品样貌。

深链可以直接发给别人某一条：

```
/preview/index.html?anim=anim/sw/Idle.vrma
/preview/index.html?model=models/Madame_TIFF.vrm&anim=anim/sw/Salute.vrma
```

## 数从哪来

页面自己不写死清单，读两份文件：

| 文件 | 谁生成 | 内容 |
|---|---|---|
| `MANIFEST.json` | `python tools/probe_meta.py --json` | 每个文件的字节数、sha256、文件内许可声明 |
| `preview/anim-index.json` | `python tools/gen_preview_index.py` | 每条动作的时长、轨道数、动骨数、姿态偏离数 |

两份都是**可重算**的，改了资产重跑一次即可；`gen_preview_index.py --check`
只比对不写，适合放进 CI 抓"加了动作忘了更新索引"。

## 「动骨 / 姿态」两列怎么读

这是判断一条动作**能不能直接接上去**的关键，光看文件名会误判：

- **动骨**：全程旋转变化 > 3° 的骨骼数。数字小 = 整段几乎没动。
- **姿态**：首帧相对 rest（T-pose）偏离 > 10° 的骨骼数。数字大 = 这条动作
  给的是一个"姿势"，不是一段"运动"。

四种组合各有含义：

| 动骨 | 姿态 | 含义 | 例 |
|---|---|---|---|
| 大 | 大 | 真正的动作片段 | `anim/sw/Salute.vrma`（动 50 姿 46） |
| 小 | 大 | **整段保持一个姿势**，不是运动 | 自研那 3 条已删；现在没有这种（`make_motion.py` 才会产生） |
| 大 | 小 | 从 T-pose 起手的动作，接到自然站姿上会先"抬一下手" | 少数 shapeweld 片段 |
| 小 | 小 | 基本站着不动，名字唬人 | `anim/sw/Catwalk.vrma`（动 19 姿 32，但动的全是手指+头 21°） |

最后一行那种会被列表标上「僵」或「静止姿势」角标 —— 这类接进数字人就是**站着不动**，
不是有动作。

## 预览 = 产品

两处刻意与平台同口径，否则"预览里好好的、上线才发现问题"：

1. **水平根位移已压平**（同 `avatar3d.js` 的 `flattenRoot()`）：hips 平移的 x/z 冻在首帧、
   y 保留。所以 `Samba`/`RunFlip` 在这边看到的是"原地做动作"，就是玩家看到的效果；
   文件里的原始位移量仍写在角标与 HUD 上（`根位移 1.13 m，已按平台规则压平`）。
2. **播放速率取自 `../anim/tuning.json`**（平台同一份）：当前 `sw/Clap2` 按 1.5× 播，
   列表里标「鼓掌（1.5×）」。手动改速度下拉只是在它之上再乘，不改变平台配置。

### 「移 N m」角标：水平根位移

列表里还会给水平根位移 > 10 cm 的动作标「移位」，并写出数值。Mixamo 那类片段常带
root motion，直接接进平台会让数字人**带着平移走出画面**：

| 动作 | 水平根位移 | 处理 |
|---|---|---|
| `RunFlip` | 1.81 m | 舞蹈/翻滚类，要接入须先剔掉 `hips` 的 `translation` 轨道 |
| `Samba` | 1.13 m | 同上 |
| `Breakdance` | 1.11 m | 同上 |
| `sw/Bow` | 0.36 m | **正常**：鞠躬本来就前倾，属动作本身，不用改 |

所以「移位」是**事实标注，不是判决** —— 幅度大且语义是"移动"的才需要处理。

### 两条待机的实测差异（`Idle` vs `WeightShift`）

同一形象、同机位、逐帧比对：

| | `anim/sw/Idle.vrma` | `anim/sw/WeightShift.vrma`（**平台默认待机**） |
|---|---|---|
| 动骨 / 姿态 | 19 / 22 | **48 / 29** |
| 右手全程位移 | **0.1 mm**（除手指外冻住） | 有持续重心转移 |
| 水平根位移 | 0.0001 m | 0.43 m（预览与平台都已压平） |
| 像素包围盒 | 高 465 / 宽 122 px | 同机位同高，手臂离体更远 |

两者**尺寸完全一致**（差 1 px），但 `Idle` 的手臂贴体更紧（宽 122 px vs 162 px），
所以看着更"实"。真正的差别在时间维度：`Idle` 除了手指之外是**冻住的**，
`WeightShift` 有持续的重心转移，`Idle` 除了 19 根手指骨抖 9° 之外是静止的。
**默认待机取 `WeightShift`**——名字叫 idle 不等于适合当待机。

> 顺带一条否掉的假设：shapeweld 全部片段的 `hips` 首帧高度 ≈ 0.95 m，比平台上
> 现有动作（0.86~0.90 m）高 5~9 cm，一度怀疑接上去脚会悬空。实测脚踝高度在
> 各动作间都是 0.10~0.13 m、脚趾 0.015~0.07 m，**没有悬空**（hips 平移相对骨架
> 生效，不是绝对世界高度）。

## 为什么 three.js 打包在仓里

`preview/vendor/three/` 里是一份 2 MB 的 three + three-vrm + VRMAnimation。
预览页要能**脱离平台单跑**（本机、内网、将来挂静态托管都行），引用
`../../hecras-platform/frontend/vendor` 这种跨仓相对路径一换机器就断。
版本与主站一致，升级时两边一起换。

## 不进镜像

`preview/` 只用于审阅，**不进 Docker 镜像**：镜像里带了它，等于把 2 MB vendor
和「哪些动作还没上线」一起送到浏览器可读路径。两道防线：

1. `backend/Dockerfile` 里 `test ! -e .../assets/avatar/preview` —— 谁把 `COPY`
   改成整块拷贝，构建当场失败；
2. `tests/_t_avatar_digital.js` 的 `T1b` —— 运行期请求
   `/assets/avatar/preview/index.html` 必须是 404。

## 能不能用 GitHub Pages 挂

**能挂，但不建议挂全量。** 按 GitHub 官方限制（2026-12 核对）：

| 项目 | 限制 | 我们 |
|---|---|---|
| 已发布站点大小 | **1 GB（硬限制）** | 全量 `models+anim+thumbs+preview` ≈ **300 MB** —— 过 |
| 带宽 | 100 GB/月（软限制，超了限速/可能停服） | 单次打开要下 1 个模型（5~19 MB），**100 GB ÷ 20 MB ≈ 5000 次**就顶到 |
| 构建 | 10 次/小时、单次部署 10 分钟超时 | 静态站，够用 |
| 仓库可见性 | GitHub Free **只支持公开仓**（私有仓 Pages 要 Pro/Team） | 见下 |
| 自定义头 | 不支持（不能设 CORS / 缓存头，`cache-control: max-age=600` 固定） | `.vrm/.vrma` 会按 `octet-stream` 发，GLTFLoader 走 arraybuffer，不影响 |

真正的卡点不是容量，是**公开**：Pages 只能从公开仓发布，等于把这些第三方资产
变成一个任何人可下载的公开资产库。而 shapeweld 的条款明确「**不得把动作片段本身
转售**」，VRoid Hub 那几款的授权也各有边界 —— 现在的用法（嵌在产品里）站得住，
挂成公开 CDN 就模糊了。血缘最薄的 shapeweld/Mixamo 那一层被放大。

要用 Pages 的话，建议只发「页面 + 缩略图 + 少量代表性动作」（≈ 9 MB，不含模型），
模型留在本地/内网，页面在没有模型时退化成清单浏览。产品本体的资产走 on-prem
镜像自带（本来就有），不需要 Pages。
