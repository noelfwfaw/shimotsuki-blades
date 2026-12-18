---
name: slashblade-addon-dev
description: "开发《拔刀剑：重锋》(SlashBlade: Resharped) 1.21.1 / NeoForge 附属模组时使用：自创 SA（SlashArts + ComboState）、SE（SpecialEffect）、自定义实体/粒子/渲染、Mixin 扩展点、1.20.1→1.21.1 API 对照、ModDevGradle 构建与 runServer 验证；并附带 mcmod 105 个附属的全量开源清单（69 个开源、29 个精读）与 69 个开源附属的特效写法索引。触发词：拔刀剑附属、重锋附属、写 SA、自创 SA、连招状态、ComboState、SlashArts、SpecialEffect、SE、刀光、幻影刃、次元斩、拔刀剑特效、拔刀剑 Mixin、刀定义 JSON、named_blades、shaped_blade、SlashBlade Resharped addon。"
version: 1.0.0
level: user
agent_created: true
---

# 拔刀剑（重锋）附属开发

## 何时用

- 给 SlashBlade: Resharped（1.21.1 / NeoForge）写附属：加刀、写自创 SA、写 SE、加自定义实体/粒子/渲染/屏幕反馈、用 Mixin 改本体行为。
- 想知道某个效果「别人是怎么写的」：先查 `references/addon-catalog.md` 找到仓库，再看 `references/effect-patterns.md` 对应条目。
- 排查 1.21.1 编译/运行问题、准备构建或 runServer 实测：看 `references/api-1211-notes.md`。

## 参考文件（按需加载，不要一次全读）

| 文件 | 内容 |
|---|---|
| `references/effect-patterns.md` | **核心手册**：SA 四种组织方式、ComboState 技巧、SA 门控/上下文/归因、持续领域、复用本体实体、自定义实体、粒子、屏幕反馈、后处理/残影/拖尾、SE 套路表、Mixin 注入点、数值设计、许可证红线 |
| `references/api-1211-notes.md` | 本体 2.0.5-1.21.1 已核对的类/方法、注册表、数据格式（刀 JSON / shaped_blade 配方 / lang 键）、14 条踩坑、1.20.1→1.21.1 对照表、ModDevGradle 构建 + runServer + 探针 + 静态校验流程 |
| `references/addon-catalog.md` | 105 个依赖附属全量清单（开源/仓库/许可证/已读标记）+ 精读仓库的首选文件速查表 |
| `references/research-notes-full.md` | 完整调研笔记（含 Gitee/GitHub 分轮明细、每个仓库的细节），需要深挖时再读 |
| `scripts/validate_addon.py` | 通用静态校验脚本：`python validate_addon.py <project_root>`（刀 JSON/配方/lang/贴图/OBJ/jar） |

## 常用工作流

### 加一把纯数据刀
1. 写 `src/main/resources/data/<modid>/slashblade/named_blades/<id>.json`（`name` 必须等于 `<modid>:<id>`；`render.model/texture` 指向 `assets/<modid>/model/...`）。
2. 写 `data/<modid>/recipe/<id>.json`（`type: slashblade:shaped_blade`，`blade` 指向刀定义，`key.B` 用 `{"type":"slashblade:blade","items":["slashblade:slashblade"],"request":{...}}`）。
3. 两个语言文件加 `item.<modid>.<id>`（以及自创 SA 的 `slash_art.<modid>.<id>` / `.desc`）。
4. `python scripts/validate_addon.py .` → `gradle build` → `runServer` 看日志。

### 写一个自创 SA
1. 选组织方式（`effect-patterns.md` §1）：轻量 → 一个 ComboState + `TimeLineTickAction`；带参数/专属实体 → SA 子类化或对象化；短促快招 → 短帧 + `clickAction`。
2. 注册：`DeferredRegister.create(SlashArts.REGISTRY_KEY, MODID)` + `DeferredRegister.create(ComboState.REGISTRY_KEY, MODID)`，在 `@Mod` 构造函数里 `.register(modEventBus)`。
3. 写状态：`startAndEnd(1600,1659).priority(50).next(TimeoutNext.buildFromFrame(30, e->SlashBlade.prefix("none"))).nextOfTimeout(e->SlashBlade.prefix("none")).addTickAction(TimeLineTickAction.getBuilder().put(tick, user -> ...).build()).addHitEffect(StunManager::setStun)`。
4. 刀 JSON 的 `slash_art` 指向 `<modid>:<sa_id>`；lang 写 `slash_art.<modid>.<sa_id>` 与 `.desc`。
5. 可选 Just 分支：`.setComboStateJust(e -> <modid>:<sa_just>)` 再注册一个强化状态。
6. 门控/归因：需要冷却/充能看 `effect-patterns.md` §3.1（`PerformSlashArtEvent`），需要按 SA 触发 SE 看 §3.2（`Cast` 上下文）。

### 写一个 SE
1. `class XxxSE extends SpecialEffect { public XxxSE() { super(requestLevel, isCopiable, isRemovable); } }` + `@EventBusSubscriber(modid = MODID)`，静态 `@SubscribeEvent` 方法里用 `event.getSlashBladeState().hasSpecialEffect(<holder>.getId())` 和 `SpecialEffect.isEffective(<holder>.get(), player.experienceLevel)` 门控。
2. 按需选钩子：`HitEvent`（挂 debuff/概率范围伤害）、`DoSlashEvent`（改色/暴击/伤害）、`UpdateEvent`（持刀每 tick 增益）、`LivingHurtEvent`/`LivingDamageEvent.Pre`（加伤/归因）。
3. 注册到 `SpecialEffect.REGISTRY_KEY`；刀 JSON `"special_effects": ["<modid>:<id>"]`；lang `special_effect.<modid>.<id>` / `.desc`。

### 需要自定义实体 / 粒子 / 屏幕反馈
- 按 `effect-patterns.md` §6（实体：继承 `EntityAbstractSummonedSword` / `Projectile` / `Entity`）、§7（粒子：`ParticleOptions` + `ParticleType` + 客户端 `TextureSheetParticle` + `RegisterParticleProvidersEvent`）、§8（payload + `ViewportEvent.ComputeCameraAngles` / `RenderGuiEvent`）选骨架。
- 1.21.1 网络用 `CustomPacketPayload` + `RegisterPayloadHandlersEvent`，客户端代码放 `Dist.CLIENT` 隔离层。

### 构建与验证
```bash
./gradlew build            # 需要能访问 maven.neoforged.net（或给 gradle 配系统代理，见 api-1211-notes §6）
gradle runServer           # 先在 run/mods/ 放 SlashBlade_Resharped-2.0.5-1.21.1.jar、run/eula.txt 写 eula=true
python scripts/validate_addon.py .
```
- 服务端只能验证注册/数据/时间线逻辑；客户端渲染与手感必须 `runClient` 或进游戏实测。
- 验证招式逻辑的套路：写临时 `@EventBusSubscriber` 监听 `ServerStartedEvent`，在僵尸身上 `setItemSlot(MAINHAND, blade)` → `state.setComboSeq(rl)` → 循环 `setLastActionTime(gameTime - t)` + `combo.tickAction(zombie)`，统计生成的实体（细节见 `api-1211-notes.md` §6）。验证完删除探针文件。

## 硬性规则（每次都要遵守）

1. **只借鉴思路，不抄代码**：GPL-3.0 / LGPL-3.0 仓库（SlashExpansion、终焉藏刀阁、Shizuku-Blade、重铸2 等）不能把代码抄进 MIT 项目；无 LICENSE 的只能当「看到有这种玩法」。许可证见 `addon-catalog.md`。
2. **1.21.1 坑**：`Drive.doSlash` 的 `yRot` 是**弧度**；`LivingEntity` 没有 `playNotifySound`（用 `level().playSound`）；SA 状态 `priority` 必须 < 1000；SA 需刀有附魔并长按右键蓄力后释放；`ItemStack` 改 NBT 用 `DataComponents.CUSTOM_DATA`。
3. **服务端/客户端分离**：注册双端；客户端渲染/粒子 Provider/屏幕反馈只放客户端事件或 `Dist.CLIENT` 隔离层。
4. **注册用 `DeferredRegister` + `DeferredHolder`**（NeoForge），不要用 Forge 的 `RegistryObject`。
5. **验证闭环**：改数据跑 `validate_addon.py`；改 Java 跑 `gradle build`；改招式跑 `runServer` 探针；最后删临时探针文件。
6. **版本以 jar 为准**：调研里多数附属是 1.20.1 Forge，写法需按 `api-1211-notes.md` §5 对照表转换（`BladeStateAccess.of`、`DataComponents`、`CustomPacketPayload`、`AttachmentType` 等）。
