# avatar-assets — 数字人形象与动作

平台 AI 数字人用的 3D 素材。**只有二进制资产，没有代码。**

```
avatar-assets/
├── models/     21 款 VRM 形象（VRoid 样本 6 + MIT 水手服 1 + VRoid Hub 6 + Rocketbox 8，文件名即上游原名）
├── anim/       10 个 VRMA 动作（MIT，tk256ailab/vrm-viewer）；anim/sw/ 下另有 27 个 Shapeweld 动作 + 6 个派生变体
├── anim/tuning.json    动作播放速率（平台与 preview 共用；当前 sw/Clap2 = 1.5、sw/ShakeNo = 0.65）
├── thumbs/     21 张预览图（我们渲染的，与形象同名）
├── unused/     2 个未接入的旧文件（留档，勿分发）
├── preview/    🔴 形象/动作审阅静态页，不进镜像（serve.py 起本地服务）
├── VERSION         本仓自身的版本号（当前 0.1.1；资产变更时升补丁位）
├── MANIFEST.json   事实快照：文件 / 字节数 / sha256 / 文件内许可声明
├── ASSETS.md       🔴 先读这个：逐项来源、许可、哪些是我们自己的
├── MOTIONS-SW.md   Shapeweld 动作的授权链与 Mixamo 血缘判定
├── LICENSE-Rocketbox.md  MIT 声明，必须随副本分发（唯一进公开路径的文档）
└── tools/
    ├── probe_meta.py        重新计算清单里的事实（递归扫子目录）
    ├── gen_preview_index.py 生成 preview/anim-index.json（动骨/姿态/根位移）
    ├── import_vroidhub.py   VRoid Hub 模型导入与许可三项核验
    └── make_motion.py       自制 VRMA（当前无自研动作，脚本留作工具）
```

`VERSION` 只标**这批资产整理/修订**的版本（不是某个 VRM/VRMA 的上游版本）：
改了动作数据（例如 `anim/sw/Idle.vrma` 的站姿修正）或增删形象就升号；
许可事实仍以 `ASSETS.md` / `MANIFEST.json` 为准，版本号不改变授权范围。

## 它怎么被用起来

`hydrodyn-platform` 把它当**子模块**（不是 vendored 复制），镜像构建时只拷需要的
数据目录与两份必须随副本分发的文件（`ASSETS.md` / `unused/` / `preview/` 不进镜像）：

```dockerfile
# hydrodyn-platform/backend/Dockerfile
COPY avatar-assets/models ./frontend/assets/avatar/models
COPY avatar-assets/anim   ./frontend/assets/avatar/anim    # 含 anim/sw/ 与 tuning.json
COPY avatar-assets/thumbs ./frontend/assets/avatar/thumbs
COPY avatar-assets/LICENSE-Rocketbox.md ./frontend/assets/avatar/LICENSE-Rocketbox.md
```

所以页面里的 URL（`/assets/avatar/models/Sakurada_Fumiriya.vrm`）与本仓的目录
结构一一对应，改目录结构或改文件名等于改前端（后端 `ai_avatars.py` 的 `id`
就是文件名去扩展名），别随意动。

本地开发：

```bash
git clone --recurse-submodules https://github.com/longavailable/hydrodyn-platform.git
# 或者已经克隆过、仓里看到的是空目录时：
git submodule update --init --recursive
```

`frontend` 仓的 `.gitignore` 里排除了 `assets/avatar/` ——
资产只在本仓有一份，前端仓不重复存。

## 许可

形象与动作是第三方资产，**许可以 `ASSETS.md` 与 `MANIFEST.json` 为准，
不适用本仓代码侧的 MIT/商业条款**。

- 6 款 VRM（`Sakurada_Fumiriya` / `Sendagaya_Shibu` / `Sendagaya_Shino` /
  `Victoria_Rubin` / `Vita` / `Vivi`）：<https://github.com/madjin/vrm-samples>
  的 `vroid/beta` 目录，**文件内声明 CC0**（该仓本身没有 LICENSE 文件，
  CC0 依据是每个 VRM 文件里的 `VRM.meta`）→ 可随产品分发。
- 1 款 VRM（`character_sailor`，上游 `VRM/sample.vrm`）+ 10 个 VRMA：
  <https://github.com/tk256ailab/vrm-viewer>，仓库 **MIT**；VRMA 规范本身不带
  license 字段，故动作只能以仓库许可为依据。详见 `ASSETS.md`。
- 6 款 VRoid Hub 形象：逐个核过 API 的 `vrm_meta` / `license`（企业商用 + 可再分发 +
  可改），作者简介无「禁止生成式 AI」限制；判定细则与作者署名见 `CANDIDATES.md`、
  `MANIFEST.json`。
- 8 款 Microsoft Rocketbox 形象 + 27 个 Shapeweld 动作：Rocketbox 是 **MIT**
  （`Copyright (c) 2020 Microsoft`），`LICENSE-Rocketbox.md` 必须随副本分发；
  Shapeweld 按站点条款第 7 条可商用、禁止转售动作本身（授权链与 Mixamo 血缘见
  `MOTIONS-SW.md`）。合计 **21 款形象 / 43 个动作，全部进镜像**。
- `unused/`：许可不明或非 CC0（`avatar.vrm` 是 `licenseName = Other`），
  **不得随产品分发**。
