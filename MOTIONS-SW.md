# Shapeweld 免费动作库（第三方，未进文档镜像）

> 这份说明**故意放在仓根而不是 `anim/sw/`**：`anim/` 整个目录会被 COPY 进镜像，
> 落在可公开读取的 `/assets/avatar/anim/` 下，许可讨论不该跟着上线。

放在 `anim/sw/` 子目录，不与上一级 MIT 那批混在一起（两批授权依据不同，混了就说不清
哪个是哪个）。**27 个全部接入平台**，随镜像落到 `/assets/avatar/anim/sw/`。

## 授权依据

来源：<https://shapeweld.com/zh/tools/vrm-animations>（站点 30 个 `.vrma`，2026-12-12 抓取）
条款：<https://shapeweld.com/zh/terms>（最后更新 2026-11-02）第 7 条，原文：

> **7. 动画片段**
> 动画库中的动画片段可以在任何项目中用于任何虚拟形象，无论是否商用；欢迎注明我们，
> 但不作要求。不得将其作为动画片段转售。

对本平台的落点：
- 商用 ✅、任何项目 ✅、署名**可选** ✅ —— 我们的私有化交付与演示都在许可内；
- 唯一限制是**不得把这些文件当作动画片段本身去转售**。平台卖的是水力学软件，
  动作只是数字人功能的一部分，不构成「转售动画片段」；
- 条款第 8 条给了投诉/下架通道（support@shapeweld.com），有争议时有明确出口。

站点的免费模型（Polygonal Mind 的 CC0 形象）与本目录无关，没有下载。

## ⚠️ 上游血缘（必须知道的一条）

文件内 `asset.generator = "Shapeweld"`，但**动画内部名字是 Mixamo 的命名习惯**：
`Bboy_Uprock`、`samba_dancing`、`Male_WaveDance`、`Male_Breakdance`、`Male_HappyIdle`、
`Standard_Walk`、`Catwalk_Idle`、`Sitting_Idle`、`Arms_Crossed_Idle`、`Weight_Shift`。
Mixamo 的授权允许「在你的项目里免费使用（含商用）」，同样禁止「把动画当独立资产再分发」
—— 与 Shapeweld 条款的使用边界一致，所以我们这种「内置使用、不单独售卖」的用法两层都不越线。

但要承认：**授权链只能举证到 Shapeweld 条款这一层，再往上没有文件证据。**
因此：
1. `ASSETS.md` 里把本目录登记为「授权依据 = 站点条款，非开源许可」；
2. 万一哪天条款变动或有人主张权利，最坏情况是本目录整体撤下 —— 代价是数字人
   动作库归零（自制的 3 条动作已按需求删除，不再有"自有兜底"）。这条风险已知，
   由产品方承担；真要留退路就得重新自制一条待机；
3. 对外公开发布（开源/上架）前若法务要求「100% 自有或开源许可」，本目录整体撤掉。

## 已接入前端（27 个）

由 `frontend/js/avatar3d.js` 的 `ANIMS` 引用为 `sw/Idle`、`sw/Wave` 等，一次载全。
其中三条承担固定角色：

| 动作 | 用途 |
|---|---|
| `sw/WeightShift` | **默认待机**（`STATE_ANIM.idle`）。`sw/Idle` 除手指外是冻住的，连播 20s 像人偶 |
| `sw/Clap2` | 鼓掌。原速一轮 4.96s 太慢，按 `anim/tuning.json` 的 **1.5×** 播 |
| `sw/NodYes` / `sw/ShakeNo` / `sw/Shrug` | 对话时最常用的三条（同意 / 否定 / 不知道），暂由状态机按需 `play()` |

带 `2` 后缀的三个（`Thinking2 / Surprised2 / Clap2`）与上一级 MIT 动作同义。
`Clap2` 已取代 MIT 的 `Clapping`（后者太快，已删）；`Thinking2`/`Surprised2` 与
MIT 那两条并存，供 A/B 对比。

## 按需求删掉的 3 条

`Laugh`（大笑）、`SitDown`（坐下）、`SittingIdle`（坐姿待机）已从仓里删除：
数字人是站着对话的，坐姿类没有使用场景；`Laugh` 与 `Happy` 语义重叠。

## 「待机 idle」这条是补抓到的

站点 30 个里的第 1 个（待机 6 秒）第一次抓取时没下来：连续抓 29 个之后按钮静默失效，
符合条款第 4 条「每个网络地址每小时/每天有次数上限」。后来单独重抓补齐，即 `Idle.vrma`。
实测它除手指外几乎不动（动骨 19 全在手指、右手全程位移 0.1 mm），所以待机仍取
`WeightShift` 而不是它——名字叫 idle 不等于适合当待机。
