# VRoid Hub 候选形象审查（2026-12-12）

用户给的 12 个 VRoid Hub 链接，逐项核对**许可**与**内容**（平台铁律：不得含国旗、
民族服饰、政治相关、反华元素（含作者/公司）、侵权）。**本文件是审计留档**：
仓里有没有这个资产看 `ASSETS.md`，这里记的是"为什么收 / 为什么不收"。

自动化入口：`tools/import_vroidhub.py`（白名单制，准入结论与本表同步）。

## 怎么核的（可复现，不需登录）

VRoid Hub 网页有 Cloudflare 拦截，但**公开 API 不受影响**，模型的许可字段就在里面：

```bash
curl -H "X-Api-Version: 11" -H "Accept: application/json" \
  https://hub.vroid.com/api/character_models/<model_id>
```

- VRM 1.0 模型：`character_model.latest_character_model_version.vrm_meta`
  （`commercialUsage` / `allowRedistribution` / `modification` / `creditNotation` …，
  字段语义见 <https://vrm.dev/licenses/1.0/>）
- VRM 0.x 模型：`character_model.license`（`corporate_commercial_use` /
  `redistribution` / `modification` / `credit` …），同一套参数也抄在
  `vrm_meta.otherPermissionUrl` 的 query 里 —— 下载到文件后仍能复核，
  `tools/probe_meta.py` 读的就是它。
- 文件大小：`original_file_size`，与下载件逐字节相等，`import_vroidhub.py` 靠它认领。

## 准入（6 款）

判据：允许**企业商用** + 允许**再分发** + 允许**修改**（我们要随镜像/`/assets` 分发文件）。

| 本仓 id | 上游名 | 作者 | 许可要点 | 内容 |
|---|---|---|---|---|
| `Madame_TIFF` | Madame TIFF | TronSpectra | 1.0 · corporation · 再分发允许 · 改允许 · 免署名 | 蓝白女仆装，无标识 |
| `Elaina_updated` | Elaina (updated) | TronSpectra | 同上 | 白色吊带 + 牛仔短裤 |
| `Vivienne_updated` | Vivienne (updated) | TronSpectra | 同上 | 藏蓝短外套 + 淡紫百褶裙 |
| `model_14` | model 14 | 4tlaz | 0.x · corporate allow · 再分发允许 · 改允许 · **必须署名** | 男学生西装校服 |
| `Saheka` | Saheka | digital_K | 1.0 · corporation · 再分发允许 · 改允许 · 免署名 | 战术风（黑裤绑带），无军队标识 |
| `Savi_combat_uniform` | Savi combat uniform | 白い白米 | 0.x · corporate allow · 再分发允许 · 改允许 · 免署名 | 黑色作战服，无国旗/军徽/军衔 |

用户口径（2026-12-12 拍板）：**战术/军事风格放行**（无国旗、军徽、军衔、政治符号即可）；
**日式学生制服不算民族传统服饰**（和服/浴衣/汉服才是），故现有 4 款校服保留、
新增校服类也可收。

`model_14` 的 `credit=necessary`：平台对外文档/致谢里必须写出「4tlaz」
（<https://x.com/Atlas_akito>）。

## 排除（6 款）

| 上游名 | 作者 | 排除理由 |
|---|---|---|
| 桜夜 -Sakuya- ver.3 | 藤依ひな | 许可 `redistribution=disallow`（禁止再分发） |
| 杏澄 -Asumi- ver.2 | 藤依ひな | 同上 |
| 天津美嘉（♀） | 鉱野貴巳 | `redistribution=disallow` **且** `modification=disallow` |
| アルケミスト | つあ a.k.a 開星 ヨキ | 作者简介原文「無断転載、**無許諾生成AI利用は禁止**です」—— 未经许可的生成式 AI 使用一律禁止，而本平台就是 AI 数字人；另挂 `ショタ` 标签 |
| （无名男角，model 1237674191566617492） | 同上 | 同上（同一作者同一立场） |
| Elaina（旧版，8506684185899357119） | TronSpectra | 与 `Elaina_updated` 同一角色旧版，许可虽允许，但不必收两份 |

**注**：前三个并不是"看起来不许"，而是许可字段里明确写了 `redistribution=disallow`；
后两个是许可允许、但作者另有禁止 AI 使用的声明 —— 许可字段与作者声明冲突时，
按更严的一侧执行。

## 内容审查（12 款 + 现有 7 款，逐张看全身图）

| 检查项 | 结果 |
|---|---|
| 国旗 / 国家或地区标志 | **0** |
| 民族传统服饰（和服、浴衣、汉服、韩服、民族纹样） | **0** |
| 政治符号、标语、政党/政治组织标识 | **0** |
| 宗教符号（十字架、佛珠、神道教器物等） | **0** |
| 反华元素（含作者名、作者简介、外链公司） | **0** |
| 军装类 | 3 款为奇幻/科幻风格（贵族军礼服 ×2、作战服 ×1），均无国徽、无军衔、无臂章 —— 按用户口径放行 |
| 侵权（与知名 IP 形象高度相似） | **0**（均为作者自述原创 OC，标注 VRoidStudio / オリジナル） |

## 关于「形象是否自带动作」

**不带。** VRM 文件里没有动画（现有 7 款 `animations` 全为 0，VRoid Hub 上这些也是纯形象）。

模型页上能看到的动作是 **VRoid Hub 官方 motion pack**，路径形如
`https://hub.vroid.com/packs/motions/<风格>/<名>-<hash>.vrma`，出现在 API 的
`personality.waiting_motion / appearing_motion / liked_motion`。12 个模型去重后只有
**5 个**文件（waiting ×2、appearing ×1、liked ×2）—— 换句话说它们**本来就是跨模型
共享**的通用动作，不是形象私有资产。

⚠️ 这 5 个**没有入库**：它们属于 VRoid/pixiv 的服务内容，没有可商用/可再分发的
许可声明。本仓动作库只用 `anim/*.vrma`（tk256ailab/vrm-viewer，MIT）。

新形象接进平台后**自动共享现有 43 个动作**（MIT 10 + Shapeweld 27 + 派生变体 6，走 humanoid
骨骼映射，与形象无关），不需要从形象里"提取"动作。
