# 拔刀剑附属「特效写法」调研笔记

> 调研对象：MC 百科 [拔刀剑：重锋](https://www.mcmod.cn/class/14899.html) 页面「依赖拔刀剑：重锋的 Mod」列表里的开源附属（2026-12）。
> 目的：借鉴它们的**思路与写法模式**，丰富本附属（霜月拔刀剑）的特效实现手段。**不复制任何代码**，文末有许可证提示。
> 说明：大部分附属是 1.20.1 Forge，少数是 1.21.1 NeoForge；模式通用，移植到 1.21.1 时注意第 5 节的 API 差异。

---

## 1. 开源附属清单（按对「特效写法」的参考价值排序）

| 附属 | 仓库 | 许可证 | 版本/加载器 | 规模与看点 |
|---|---|---|---|---|
| SlashExpansion 拔刀剑扩展 | [lisheng233/SlashExpansion](https://github.com/lisheng233/SlashExpansion) | GPL-3.0 | 1.20.1 Forge | 12 个自创 SA、13 个 SE、4 个自定义实体、2 个自定义粒子、4 个 Mixin；薄壳 ComboState + `specialattack` 类 + 自定义实体 + 屏幕震动/闪光客户端桥 |
| 终焉藏刀阁 / 湮灭之刃 | [RLlufee/slashblade-finale-blade-sanctum](https://github.com/RLlufee/slashblade-finale-blade-sanctum) | GPL-3.0 | 1.20.1 Forge | 21 个 SE、301 个渲染相关类、24 个 Mixin、12 个网络包；后处理 Shader、玩家残影捕获、Tooltip 渲染器、`SpecialEffectSupport` 工具库 |
| Shizuku-Blade | [BBuWan22/Shizuku-Blade](https://github.com/BBuWan22/Shizuku-Blade) | LGPL-3.0 | 1.20.1 Forge | 14 个 SA（`sa/*` 独立类）、4 个 SE、大量客户端 Shader/屏幕效果；`PlayerTickEvent + Map<UUID,Data>` 持续型招式（龙卷斩/燕返） |
| 墨染琴弦的拔刀剑核心 | [mrqx0195/mrqx-s-Slashblade-Core](https://github.com/mrqx0195/mrqx-s-Slashblade-Core) | MIT | 1.20.1 Forge | 附属开发库：Mixin `ComboState.Builder.build()` 发事件、`ISlashBladeEntity` 让自定义生物用拔刀剑连段、VMD 动画转换、实体同步包 |
| 丛雨丸（NeoForge 1.21.1 移植） | [Lilizi-ovo/Slashblade-Murasame-NeoForge-1.21.1](https://github.com/Lilizi-ovo/Slashblade-Murasame-NeoForge-1.21.1) | MIT | **1.21.1 NeoForge** | 4 个 SA、3 个 SE、自定义实体 `EntityMurasameSoul`、空间斩粒子；NeoForge 1.21.1 写法可直接对照 |
| 丛雨丸（原版） | [seliaYYDS/Slashblade-Murasame](https://github.com/seliaYYDS/Slashblade-Murasame) | MIT | 1.20.1 Forge | `SpatialSlash` 空间斩、`SpatialParticleEffects`、31 个事件类、网络同步（灵魂可见性/开关） |
| 幻想塑愿 | [FD-FantasyDesire/Fantasy-Desire-Slashblade](https://github.com/FD-FantasyDesire/Fantasy-Desire-Slashblade) | 无 | 1.20.1 | 24 个 SE、16 个自定义实体（光束/幻影剑/过载）、`ParticleUtils`/`RenderUtils` |
| 斩无不断 2 (KaBlade) | [JDJades/KaBlade](https://github.com/JDJades/KaBlade) | MPL-2.0 | 1.20.1 | 自定义后处理管线（冰冻/电流/圣光 Shader）、自定义实体与 30 个网络包 |
| 千界万锻 | [Tonywww2/SlashBlade-SenDims](https://github.com/Tonywww2/SlashBlade-SenDims) | 无 | 1.20.1 Forge | 696 个 Java、303 个 Mixin；对本体 `SuperSlashArts`/`ComboStateRegistry` 做 Mixin 扩展、大量视觉包 |
| 剑圣之境 (Skydeity) | [SakuraSkydeity/SlashBlade-Skydeity](https://github.com/SakuraSkydeity/SlashBlade-Skydeity) | 无 | 1.20.1 Forge | 14 个 SE、29 个自定义实体、65 个渲染类；Mixin 斩击特效渲染器/刀渲染 |
| 拔刀剑开发模板 | [Moflop/BladeDevTemplate](https://github.com/Moflop/BladeDevTemplate) | MIT | 1.20.1 Forge | 最小可运行模板：一个 SA + 一个 SE + 刀渲染烘焙 Handler，注释详细 |
| 赤霄 | [maple-days/Slashblade-Chixiao](https://github.com/maple-days/Slashblade-Chixiao) | MIT | 1.20.1+ | 自定义 `ChixiaoDrive` 实体 + 自定义 Renderer + Tooltip 处理 |
| 重锋：施魔更哥 | [mrqx0195/SlashBlade-Resharped-I-need-more-enchantment](https://github.com/mrqx0195/SlashBlade-Resharped-I-need-more-enchantment) | GPL-3.0 | 1.20.1 | 用 Mixin 改原版配方/附魔行为的小体量范例 |
| 实用扩展 ExUS | [MARYT-Studio/ExtremelyUsefulSlashBlades](https://github.com/MARYT-Studio/ExtremelyUsefulSlashBlades) | MIT | 1.20.1 | 体量小（7 个 Java），适合看工程骨架 |
| 日系附属包复刻 | [MARYT-Studio/SlashBlade-Japanese-Addon-Pack-Revived](https://github.com/MARYT-Studio/SlashBlade-Japanese-Addon-Pack-Revived) | MIT | 1.20.1 | 4 个 SE、10 个自定义实体（DriveEx/PhantomSwordEx/AquaEdge…）、9 个 Mixin、按键包 |
| 最后的太刀匠人 | [0999312/The-Last-Smith](https://github.com/0999312/The-Last-Smith) | MIT | 1.20.1 | 本体作者自己的大附属，侧重刀与剧情，特效代码少 |
| 旧梦重铸 (SEAC) | [rianfalltwilight-lab/seac-slashblade-old-dream-reforged](https://github.com/rianfalltwilight-lab/seac-slashblade-old-dream-reforged) | 自定义 | **1.21.1 NeoForge** | 150 个 Mixin（大量是渲染探针/兼容层），可看 1.21.1 下如何兼容旧渲染行为 |
| 重锋 Fabric 移植 | [Sh1roCu/SlashBlade-Refabricated](https://github.com/Sh1roCu/SlashBlade-Refabricated) | MIT | 1.21.1 Fabric | 本体全量移植，可看 1.21.1 的 `SlashBladeEvent`/实体渲染状态写法 |
| SLB | [XiaoyuLack/SLB](https://github.com/XiaoyuLack/SLB) | 未核实 | **1.21.1 NeoForge** | 纯数据驱动的 SE 系统（描述：data-driven special effect） |
| 雫 (Shizuku Blade) | [BBuWan22/Shizuku-Blade](https://github.com/BBuWan22/Shizuku-Blade) | LGPL-3.0 | 1.20.1 Forge | 同上 |

> 说明：本节表格是第一轮（GitHub 搜索驱动）重点精读的仓库；**mcmod 页面的 105 个依赖附属的完整开源状态、仓库与是否已读见文末第 8 节全量清单**。第一轮真正读过源码的列表内附属是 6 个（SlashExpansion、雫拔刀剑、丛雨丸、墨染琴弦核心、终焉藏剑阁、幻想塑愿），其余 63 个开源附属尚待精读。
> 「无许可证」表示仓库没有 LICENSE 文件，默认保留所有权利——**只能读思路，不能借代码**。

---

## 2. 一个 SA 的两种组织方式

**A. 薄壳状态 + 独立招式类**（SlashExpansion、Skydeity、Finale、Shizuku 都用这种）

ComboState 只负责「什么时候触发、多久收招、音效」，真正的出招逻辑放在独立的 `xxxSlash.doSlash(entity, …)` 里：

```java
// SlashExpansion 的写法（示意，非原文）
COMBO_STATES.register("xxx", () -> ComboState.Builder.newInstance()
    .startAndEnd(400, 459).priority(50).motionLoc(DefaultResources.ExMotionLocation)
    .next(ComboState.TimeoutNext.buildFromFrame(15, e -> SlashBlade.prefix("none")))
    .nextOfTimeout(e -> MOD.prefix("xxx_end"))
    .addTickAction(ComboState.TimeLineTickAction.getBuilder()
        .put(2, e -> AttackManager.doSlash(e, -30F, Vec3.ZERO, false, false, 0.1F))
        .put(3, e -> XxxSlash.doSlash(e, damage))
        .build())
    .build());
// 单独的收刀状态 xxx_end：nextOfTimeout -> none，tick 0 播收刀音，releaseAction(ComboState::releaseActionQuickCharge)
```

好处：招式逻辑可以写几百行、带自己的实体/粒子/冷却；状态表保持一屏可读。我们目前把时间线内联在 `ShimotsukiComboStates` 里，招式变复杂后建议拆出 `specialattack/` 包。

**B. 在 `SlashArts` 的 lambda 里做出招前副作用**（Finale）

```java
ARTS.register("xxx", () -> new SlashArts(entity -> {
    if (entity instanceof Player p && !p.level().isClientSide) XxxLogic.prepareCast(p); // 预置场地/冻结/记坐标
    return ModComboStates.XXX_STATE.getId();
}));
```

适合「先布场再出招」的奥义（领域、时间停止、落点标记）。注意该 lambda 在 `doChargeAction` 判定时就会被调用，副作用必须幂等/可重入。

**C. 短帧 + `clickAction`**（BladeDevTemplate）

模板用 `startAndEnd(1100, 1122)`（约 11 tick 的短动作）+ `.clickAction(TemplateSa::doSpecialAttack)`，并在 tickAction 里挂 `UserPoseOverrider::resetRot` 修正姿态。适合「按下即发、不拖泥带水」的快招；`nextOfTimeout` 直接接本体 `slashblade:aerial_rave_a1_end` 这类现成收招状态。

---

## 3. 特效写法分类手册

### 3.1 持续型 / 领域型效果：`ServerTickEvent + Map<UUID, State>`

代表：Shizuku `sa/TornadoSlash.java`、`sa/TsubameGaeshi.java`；Finale `specialeffect/CausalityCollapse.java`。

- 施放时把 `record Data(Vec3 center, float damage, int tick, …)` 放进 `ConcurrentHashMap<UUID, Data>`，并播一次音效；
- `@SubscribeEvent onPlayerTick`：每 tick 自增，按 `tick % 5 == 0` 做拉拽/伤害/粒子，`tick % 20 == 0` 变调播音，到 `duration` 做终结爆发并移除；
- 拉拽就是给范围内 `LivingEntity` 累加 `setDeltaMovement`（朝中心归一化 × 距离衰减 + 少量上抛）；
- 伤害用 `entity.hurt(level.damageSources().playerAttack(player), dmg)`，或直接调本体 `AttackManager`/`SakuraEnd.doSlash` 让拔刀剑自己的伤害缩放生效。

要点：这类效果**不需要自定义实体**，只靠 tick 事件和 UUID 表，最容易做也最稳；记得 `ServerStoppingEvent`/玩家下线时清理表（Finale 有做）。

### 3.2 复用本体实体做「多段/连发」

- `EntitySpiralSwords`：`startRiding(user,true)` + `setDelay(360/count*i)` 环绕，`doFire()` 沿轨道径向射出（我们在「千本舞」已用）；
- `EntityStormSwords`：骑在**目标**身上，20 tick 后自动朝目标齐射——需要先锁定目标实体；
- `EntityBlisteringSwords` / `EntityHeavyRainSwords`：同上，骑施术者/目标，看 `SummonedSwordArts` 的调用参数即可；
- `EntitySlashEffect`（弧光）、`EntityDrive`（幻影刃/波刃，`roll` 控制横竖）、`EntityJudgementCut`（次元斩）；
- `AttackManager.doSlash` / `SakuraEnd.doSlash(player, roll, color, offset, critical, ?, damage, KnockBacks.toss)` 可以带自定义伤害和击退，Shizuku 的燕返就是三连 `SakuraEnd.doSlash` + 不同 roll/offset 拼出来的。

### 3.3 自定义实体（继承 `EntityAbstractSummonedSword`）

代表：SlashExpansion `entity/SenbonzakuraSwordEntity`、`WanJianGuiZongSwordEntity`；日系包 `EntityDriveEx/PhantomSwordEx`。

- 直接继承本体的召唤剑基类，自动获得飞行、命中、剑形渲染和颜色；
- 构造里 `setPierce((byte)n)`、`setNoGravity(true)`；需要额外参数（速度、目标偏移）就 `SynchedEntityData.defineId` + `EntityDataAccessor`；
- 覆写 `onHitEntity`：`((ServerLevel)level()).sendParticles(ParticleTypes.CHERRY_LEAVES, …)` 再 `super.onHitEntity`；
- 用静态计数器（`PhantomSwordTracker.onCreated/onRemoved`）限制同屏数量；
- 客户端自定义外观 = 注册 `EntityRenderer`（Chixiao 的 `RenderChiXiaoDrive`、日系包的 `RenderDriveEx` 都可参考思路）；1.21.1 需要自己的 `EntityType` 注册 + 客户端 `EntityRenderersEvent.RegisterRenderers`。

### 3.4 自定义粒子

代表：SlashExpansion `particle/GlowParticle`、`RuneParticle` + `*ParticleOptions`。

- `record XxxParticleOptions(int color, float size, int life, …) implements ParticleOptions` + 对应 `ParticleType`（`DeferredRegister<ParticleType<?>>`）；
- 客户端 `TextureSheetParticle` 子类：`setColor` 拆 RGB、`setAlpha`、`quadSize` 做缩放曲线（GlowParticle：`0.70 + 0.45*sin(t*π)` 先胀后缩，alpha 按 `(1-t)^1.5` 收尾，`hasPhysics=false`）；
- 贴地法阵/光环：重写 `render(VertexConsumer, Camera, float)`，用 `poseStack` 绕 Y 自转 + 水平朝向，做扩散淡出（RuneParticle）；
- 服务端 `ServerLevel.sendParticles(options, x,y,z, count, dx,dy,dz, speed)` 触发；
- 贴图放 `assets/<modid>/textures/particle/`，在 `RegisterParticleProvidersEvent` 里 `register(new XxxParticle.Provider(sprites))`。

### 3.5 屏幕级反馈（镜头震动、闪光、暗角）

代表：SlashExpansion `client/ClientSfx` + `net/SfxMessage`。

- 服务端在命中/奥义时发一个自定义包（颜色、强度、持续 tick、震动幅度）；
- 客户端收到后存静态状态，`TickEvent.ClientTickEvent` 倒计时衰减；
- 镜头震动：`ViewportEvent.ComputeCameraAngles` 里按剩余时间平方衰减给 yaw/pitch/roll 叠加 `sin(time*7.31)` 类抖动；
- 闪光/暗角：`RenderGuiEvent` 用 `GuiGraphics` 画全屏半透明色块（`fillGradient`/`blit` 径向渐变贴图）。

### 3.6 后处理 Shader / 残影 / 屏幕覆盖

代表：Shizuku `TimeStopShaderManager/CosmicShaders`、KaBlade `LimpidityPostPipeline/ElectricSkillPostPipeline`、Finale `AfterimageCapture`、Shizuku `TimeStopScreenEffect`。

- 自定义 PostChain（`assets/<modid>/shaders/post/*.json` + `shaders/program/*.fsh/vsh`）在 `RegisterClientReloadListenersEvent`/`ClientTickEvent` 里加载并挂到 `Minecraft.getInstance().gameRenderer`；
- 残影（Finale `AfterimageCapture`）：只在 CPU 上调用玩家模型的 `renderToBuffer` 把顶点收进 `float[]`（每面 12 个 float），再用半透明 `RenderType` 画出来，不碰 GL 状态、不走盔甲/手持层——性能友好；
- 这些是「锦上添花」，但工作量和兼容风险（光影/加速渲染 mod）最高，建议最后做。

### 3.7 特殊效果 SE（SpecialEffect）的写法

基类（本体 2.0.5 确认）：

```java
public SpecialEffect(int requestLevel)                       // 需求等级
public SpecialEffect(int requestLevel, boolean isCopiable, boolean isRemovable)
public static boolean isEffective(SpecialEffect se, int level) // requestLevel <= level
```

注册到 `SpecialEffect.REGISTRY_KEY`（`slashblade:special_effect`），自己的命名空间；刀 JSON 的 `"special_effects": ["<modid>:<id>"]` 引用。常见套路：

| 套路 | 做法 | 代表 |
|---|---|---|
| 攻击给目标挂 debuff | `SlashBladeEvent.HitEvent` → `hasSpecialEffect(id)` → `target.addEffect(...)` | SlashExpansion `AbyssWhisper` |
| 命中概率触发范围伤害 | `HitEvent` + `Random` 概率 + `AABB` 内 `getEntitiesOfClass` + `hurt` | `DragonSoulResonance` |
| 等级门槛 + 自我增益 | `SlashBladeEvent.UpdateEvent`（每 tick，`event.isSelected()` 时）+ `isEffective(se, player.experienceLevel)` + `addEffect` 短时长 | 丛雨丸 `MurasameBlessing`、Shizuku `Jingxin` |
| 改斩击本身（颜色/暴击/伤害） | `SlashBladeEvent.DoSlashEvent`：`event.getSlashBladeState().setColorCode(...)`、`event.setCritical(true)`、`event.setDamage(...)` | `MurasameBlessing` |
| 永久解锁标记 | 击杀特定 Boss 时 `blade.getOrCreateTag().putBoolean(KEY, true)`（1.21.1 用 `DataComponents.CUSTOM_DATA`） | `DragonSoulResonance` |
| 冷却 | `Map<UUID, Long>` + `gameTime - last < cooldownTicks` | Finale `SpecialEffectSupport.tryStartCooldown` |
| 低血量/条件分支 | 读 `player.getHealth()/getMaxHealth()`、经验等级等决定触发 | `MurasameBlessing` |
| 工具类 | 方向基向量（right/up/forward）、`centerOf`、按距离排序的 `radialTargets` | Finale `SpecialEffectSupport` |

可用的本体事件钩子（2.0.5 `SlashBladeEvent` 内部类）：`DoSlashEvent`、`HitEvent`、`UpdateEvent`、`UpdateAttackEvent`、`PerformSlashArtEvent`、`ChargeActionEvent`、`NextComboEvent`、`NextOfTimeOutComboEvent`、`AddKillCountEvent`、`AddProudSoulEvent`、`PowerBladeEvent`、`SummonedSwordOnHitEntityEvent`、`BladeStandTickEvent`、`BladeStandAttackEvent`、`BreakEvent`。再配合 NeoForge 的 `LivingHurtEvent`/`LivingDeathEvent`/`PlayerTickEvent` 基本够用。

### 3.8 Mixin 扩展本体

- 核心库做法：`@Mixin(ComboState.Builder.class)` 注入 `build()` HEAD，抛一个 `ComboStateRegistryEvent` 让其它附属能在构建后修改连段（`mrqx-s-Slashblade-Core`）；
- 保护类：`@Inject(method = "setHealth", at = @At("HEAD"), cancellable = true)` 拦截血量下调（SlashExpansion `LivingEntityMixin`）；
- 渲染/兼容类：改 `SlashEffectRenderer`、`DriveRenderer`、`WavefrontObject`、`ModelResourceLoader` 等（Skydeity、Shizuku、SenDims 都大量使用）；
- `ISlashBladeEntity`（核心库）：让自定义生物也能走拔刀剑连段，需实现 `canProgressCombo/canUseCombo/getAttackableEntities/processTargetList` 等。

### 3.9 数据驱动

- 刀 JSON 的 `special_effects`/`sword_type`/`root_combo`/`slash_art` 字段（我们已在用）；
- SLB 的做法是把 SE 的行为也做成数据（JSON 驱动数值/触发条件），适合做「很多同类 SE 只差数值」的情况；
- 绝大多数附属的数值都收进 config（`SlashExpansionConfig.Se.Xxx.xxx()`），方便服主调平衡——我们目前是硬编码常量，可考虑后续抽成配置。

---

## 4. 对「霜月拔刀剑」的落地建议（按性价比排序）

1. **给「天霜」补一个自创 SE**（写 1 个类 + 注册 + lang 键，成本最低）：
   - 思路参考 `MurasameBlessing` + `DragonSoulResonance`：`requestLevel = 30`；`HitEvent` 时对目标挂 2 秒缓慢/凋零并撒霜粒子；`DoSlashEvent` 把剑光临时染成冰蓝；`UpdateEvent` 里经验 ≥ 30 时给自身抗性提升。
   - 刀 JSON 加 `"special_effects": ["shimotsuki:xxx"]` 即可，无需改数据格式。
2. **给两个 SA 补「收刀子状态」**：照 SlashExpansion 的模式，把 `nextOfTimeout` 指向 `shimotsuki:hyourin_requiem_end`（tick 0 收刀音、`releaseAction(ComboState::releaseActionQuickCharge)`），让动作衔接更像本体 SA。
3. **持续型 SA / 领域**：照 `TornadoSlash`，用 `ServerTickEvent` + `Map<UUID, State>` 做「冰轮·霜域」：施放后在原地留 80 tick 的冰霜领域，周期拉拽+减速+粒子。不依赖新实体，服务端可完整模拟验证。
4. **自定义粒子**：照 `GlowParticle`/`RuneParticle` 做「霜月光环」贴地法阵，用于 SA 起手；需要 ParticleType/ParticleOptions/客户端 Provider 与一张 16×16 或 32×32 粒子贴图。
5. **自定义实体**：继承 `EntityAbstractSummonedSword` 做「霜刃」追踪剑（带自己的 `SynchedEntityData` 参数、命中爆霜粒子），用于「千本舞」的强化版。
6. **屏幕反馈**：照 `ClientSfx` 发一个 payload 做命中闪光 + 轻微镜头震动（1.21.1 用 `CustomPacketPayload` + `PayloadRegistrar`）。
7. **Shader / 残影**：优先级最低，涉及光影兼容，最后再考虑。

---

## 5. 1.20.1 Forge → 1.21.1 NeoForge 移植注意（这些附属大多是 1.20.1）

| 1.20.1 Forge | 1.21.1 NeoForge（我们当前） |
|---|---|
| `net.minecraftforge.registries.DeferredRegister` / `RegistryObject` | `net.neoforged.neoforge.registries.DeferredRegister` / `DeferredHolder` |
| `@Mod.EventBusSubscriber` | `@EventBusSubscriber(modid = …)` |
| `blade.getCapability(ItemSlashBlade.BLADESTATE)` | `BladeStateAccess.of(stack)`（本体 1.21.1 的 attachment/data component 封装） |
| `blade.getOrCreateTag()` 存 NBT | `stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY)` / `stack.set(DataComponents.CUSTOM_DATA, …)` |
| `SimpleChannel` 网络 | `CustomPacketPayload` + `RegisterPayloadHandlersEvent` + `PayloadRegistrar` |
| 实体 `PlayMessages.SpawnEntity` / `createInstance` | `EntityType` 注册 + `EntityRenderersEvent.RegisterRenderers`，需要自定义生成数据时实现 `IEntityWithComplexSpawn` |
| `TickEvent.PlayerTickEvent` | `PlayerTickEvent`（`net.neoforged.neoforge.event.tick.PlayerTickEvent`，Post/Pre 分开） |
| `ViewportEvent.ComputeCameraAngles` / `RenderGuiEvent` | 同名（包名 `net.neoforged.neoforge.client.event.*`） |

---

## 6. 许可证与合规提示

- **GPL-3.0**（SlashExpansion、终焉藏刀阁、施魔更哥）：可读思路，**不能**把代码抄进本 MIT 项目。
- **LGPL-3.0**（Shizuku-Blade）：同上，代码层面需保持距离。
- **MPL-2.0**（KaBlade）：文件级 copyleft，借鉴思路可以，复制文件不行。
- **MIT**（核心库、丛雨丸、模板、日系包等）：可以借用代码但需保留原作者版权与许可声明；本笔记仍然建议**按思路重写**，保持我们代码风格统一（`ShimotsukiComboStates` 那种内联/组合式）。
- **无 LICENSE**（Skydeity、千界万锻、幻想塑愿）：默认保留所有权利，只能作为「看到有这种玩法」的参考。

---

## 7. 精读文件索引（供后续查阅）

- SlashExpansion：`registry/SlashExpansionSlashArtsRegistry.java`、`registry/SlashExpansionComboStateRegistry.java`、`specialeffect/AbyssWhisper.java`、`specialeffect/DragonSoulResonance.java`、`entity/SenbonzakuraSwordEntity.java`、`entity/WanJianGuiZongSwordEntity.java`、`particle/GlowParticle.java`、`particle/RuneParticle.java`、`client/ClientSfx.java`、`mixin/LivingEntityMixin.java`
- Shizuku-Blade：`registry/SASlashArtRegistry.java`、`se/Jingxin.java`、`se/SERegistry.java`、`sa/TornadoSlash.java`、`sa/TsubameGaeshi.java`、`client/TimeStopShaderManager.java`、`client/SynthwaveShaderRenderer.java`
- 终焉藏刀阁：`registry/ModSlashArts.java`、`common/SpecialEffectSupport.java`、`specialeffect/CausalityCollapse.java`、`specialeffect/VoidDominion.java`、`client/fx/AfterimageCapture.java`、`render/network/FxClientBridge.java`
- mrqx 核心库：`events/ComboStateRegistryEvent.java`、`mixin/common/MixinComboStateBuilder.java`、`entity/ISlashBladeEntity.java`、`entity/ai/goal/SimpleSlashGoal.java`
- 丛雨丸：`Slasharts/SpatialSlash.java`、`Slasharts/SpatialParticleEffects.java`、`Specialeffects/MurasameBlessing.java`、`Registry/SlashArtsRegistry.java`、`Registry/ComboStateRegistry.java`
- 模板：`init/BdtComboStates.java`、`specialeffects/HealSe.java`
- 本体侧参考（反编译 2.0.5）：`SlashBladeEvent.java`、`registry/specialeffects/SpecialEffect.java`、`ability/SummonedSwordArts.java`、`registry/combo/ComboState.java`、`item/ItemSlashBlade.java`

---

## 9. 第二轮：其余开源附属速读（2026-12-18）

第二轮覆盖了第一轮没碰的开源附属：**19 个 Gitee 仓库**（dinzeer 的 17 个 + yakumov、cloudyplayer）全部拉了文件树并挑读源码；**19 个 GitHub 仓库**拉了文件树（1 个 NegoreRouse 拉取失败），其中 10 个挑读了源码。仍属"工具/兼容/数据"性质、只记结论没读代码的有：拔刀剑 JS、超多附魔增效、拔刀皮肤、Patchouli、True POWER: Optimization、视检、骐骥刀剑风云、合成表修复、渲染修复补丁、更容易的耀魂碎片、SlashBladeAPI、加速渲染兼容、重铸2、炼金王国、尼格洛兹、最后战线附属包、红樱（仓库几乎为空）、繁星枯朽之外的小仓库等。

### 9.1 Gitee 上的开源附属（dinzeer 系为主）

| 附属 | 仓库 | 规模（Java） | 特色写法 |
|---|---|---|---|
| [SR] 异界之刃 Srelic | dinzeer/Srelic | 220（26 SA、89 SE、21 实体） | 自写 `SeEX` SE 基类；`BlackHolePro` 自带多部件实体支持的射线检测；Mixin `SummonedSwordArts.onInputChange` 改写召唤剑输入 |
| [YA] 幻想之刃 yakumoblade | yakumov/slashblade-yakumoblade | 195（40 SA、41 SE、49 实体） | `MagicCircleEntity` 抽象法阵实体；Mixin `SlashEffectRenderer.render` 按 SE 替换斩击渲染；自定义 `FeverJudgementCutEntity` |
| [BC] 混乱处刑 | dinzeer/the-blade-of-chaos49 | 130（6 SA、18 SE、3 实体） | `AuraRingEntity` 扩散环 AoE；`BladeFlashEntity`；`SyncEntityStatusPacket` 实体状态同步 |
| [SD] 繁星枯朽 | dinzeer/StellerDancy | 71（4 SA、17 SE、8 实体） | `TrackingShardBlade` 追踪碎片（`TrailedProjectile` 拖尾）；`WaitingTick` 延迟任务调度做多目标闪现处决；Mixin `SlashEffectRenderer` 改色 |
| [PRS] 炼金重铸计划·七罪新约 | dinzeer/project-saligia-reborn | 43（6 SA、16 SE） | `BaseSaligiaSe` 基类 + 七罪主题 SE；`SaligiaSummonSwordEntity` |
| [FRS] 同调造物·所罗门 | dinzeer/resonantis-shelomoh | 35（2 SA、8 SE、3 实体） | `BlackHoleEntity` / `BladeRiftEntity`；`JustHole` 用"Just 层数"堆栈管理决定招式分支 |
| [SDER] 双刃重铸 | cloudyplayer/DoubleEdgedReforged | 27（11 Mixin） | 双刀/副手体系：`LayerMainBladeDualHardpointMixin`、`ItemSlashBladeMixin`、`PlayerAnimationOverriderMixin` 等 |
| 山樱之刃 | dinzeer/slash-blade-resharped-yamazakura | 21（2 SA、1 Mixin） | Mixin `EntitySlashEffect.tick` 在刀光飞行路径上做 `clip` 检测地面并生成落地粒子 |
| 御神狐之刃 / 刀绘卷 / 神鸟之刃 / 伪格雷普终境之刃 / 狐月刀改 / 炼狱真红 / 双刃等 | 见全量清单 | 7–23 | 以 SE/SA 数值与状态类为主，体量小、适合看注册骨架 |
| 荧光惊异 / 一点也不极端的拓展 / 巴鲁蒙格 / CialloBlade | 同上 | 5–11 | 单点小功能（SE、Mixin `ItemSlashBlade`） |

**Gitee 侧提炼出的新写法**：

1. **SA 直接继承 `SlashArts` 并重写 `doArts(type, user)`**：在返回连招状态前做自己的扣费/额外生成/条件判断（`SchrodingerSlashArts` 自扣耀魂或耐久并循环生成剑雨；`ErosionDomainSA` 把连招状态构建方法 `createComboState()` 放进 SA 类本身，并生成自定义领域实体）。`ErosionDomainSA` 的注释还提到：领域唯一性用"玩家 persistentData 里存上一个领域 UUID"判断，而不是扫描附近实体。
2. **`MagicCircleEntity`（抽象 `Projectile` 基类）**：`setXRot(90)` 平铺，`rotationAngle` 逐 tick 自增 + `getRenderRotation(partialTicks)` 最短路径插值，`doEffect()` 抽象方法交给子类，`LIFE_TIME` 走 `SynchedEntityData`，超时 `discard()`。做"贴地法阵"可以直接照这个结构。
3. **纯 `Entity` 子类的领域实体**（`ErosionDomainEntity`）：`noPhysics = true`、`DURATION_TICKS = 600`、每 20 tick 扫 `AABB.inflate(RADIUS)` 做伤害；`RADIUS` 常量注释强调**伤害判定与渲染光圈必须共用同一个值**。
4. **扩散环 AoE**（`AuraRingEntity`）：`MAX_SCALE / LIFE_TIME / DAMAGE / COLOR` 四个同步参数 + `damageDone` 一次性伤害，配客户端渲染器按 tick 放大。
5. **延迟任务调度**（`WaitingTick.schedule(tick, runnable)`）：把"第 N tick 做什么"排进队列，`ThousandShadowKill` 用它做"对每个目标每 2 tick 闪现斩一次"的多目标处决，并用 `player.getCooldowns().addCooldown` 做物品冷却。
6. **Mixin 改本体输入/渲染**：`SummonedSwordArts.onInputChange` 注入并 `ci.cancel()` 可整段替换召唤剑输入行为；`SlashEffectRenderer.render*` HEAD 注入 + `ci.cancel()` 可按刀/SE 切换整套斩击渲染器；`EntitySlashEffect.tick` HEAD 注入可加路径粒子。
7. **`SeEX` 自定义 SE 基类**：把 `hasSpecialEffect(blade, id, experienceLevel)` 封装成静态方法，SE 类只写业务（`PathOfAbundance`：每 100 tick 给 8 格内玩家治疗+抗性，攻击 30% 概率清自身 debuff）。
8. **实体附加能力同步包**（`SyncEntityStatusPacket`）：服务端改实体 capability → 发包 → 客户端 `Minecraft.getInstance().level.getEntity(id)` 上写回（1.21.1 可用 `AttachmentType` + `CustomPacketPayload` 替代）。

### 9.2 GitHub 上第二轮挑读的附属

| 附属 | 仓库 | 规模 | 特色写法 |
|---|---|---|---|
| [TTEB] The 28th Blade | mrqx0195/The-28th-blade | 198 Java（15 SA、25 SE、12 Mixin） | `@WrapMethod` 包住 `ComboState.tickAction` 统计每个刀的 SA 释放；`LivingDamageEvent.Pre` 里按 `getDirectEntity()` 类型做"斩击伤害"归因；自定义 `EntityThaumaturgeSpellJudgementCut extends EntityJudgementCut` |
| [PL] 原初 Primeval | tianyi1234567/primeval | 116（30 SA、28 SE、24 实体） | `AreaAttackEnity extends BaseTickProjectile` 随时间扩大范围（`5.0 * tick/(tick+5)`），`List<UUID> isAttack` 记录已命中目标避免重复伤害 |
| [SS] 布景之杖 scenery-blade | congyumeow/scenery-blade | 61（6 SA、5 实体） | **`SaChargeGate`：用 `PerformSlashArtEvent` 做 SA 充能门控**（未满时 `event.setComboState(幻影刃)` 并 actionbar 提示）；`ErosionDomainSA/Entity` 领域 |
| 归途 Return Journey | FreeParting/SlashBlade-Return-Journey | 43（13 SA、5 实体） | 13 个 SA 类 + 各自实体（`FoxTailSwordEntity`、`GuituKonghaiSwordEntity` 等） |
| 星源 Star-Source-Blade | WoZhiZhan/Star-Source-Blade | 48（12 SA、4 实体） | SA 子类重写 `doArts` 做概率/资源分支；`EntityTrackingStormSwords` 追踪剑雨 |
| 纯银星 silverstar | YzchNothing/silverstar | 89（2 SA、10 实体、8 Mixin） | `MeteorTrail` 固定间距轨迹点列做帧率无关拖尾；8 个渲染 Mixin 改刀光/次元斩/幻影剑/锁定圈渲染 |
| 无锋道 RoughBlade | catmoon233/RoughBlade | 45（15 Mixin） | **Mixin `ComboCommands.initDefaultStandByCommands` 往待机指令表注入新按键组合**（如 `L_DOWN + R_CLICK → 自定义状态`）；`DoSlashAttackMixin` 改斩击攻击 |
| 拔刀生物 SlashBlade-Mobs | mrqx0195/SlashBlade-Mobs | 59（18 实体、4 Mixin） | 村民/僵尸/骷髅用拔刀剑：`VillagerSlashGoal extends SimpleSlashGoal`，按职业等级决定能否 RapidSlash/AirAttack/VoidSlash/JustSA |
| True POWER | mrqx0195/true-power | 107（3 SA、30 Mixin） | 重写本体 `void_slash` 等状态（更高 priority 500 + `UserPoseOverrider.setRot` 逐 tick 姿态 + 配置化伤害） |
| 百构流派 Blade-Tetra | Bluelgin/Blade-Tetra-Forged-Styles | 785（44 Mixin） | 大型"流派"框架，MixIn `ComboState`/`ItemSlashBlade`/输入等；量太大只看了结构 |
| 致命拔刀计划 LSP | roylinglrl/LethalSteelProject | 21（3 SA、6 SE） | `BleedingCutting`：命中给目标挂"流血累积"capability（耀魂 > 2000 时层数更高）；`DualBladeMain/off` 双刀 SE |
| 湮灭之刃 | Arcsea/AnnihilationBlade | 59（4 SA、9 Mixin） | Mixin `ServerLevel.addEntity` HEAD `cancellable` 拦截特定实体注册（配合强制移除实现"彻底抹除"） |
| 其他 | SlashBladeTetra、布景之杖外的小仓库、Slash Illager、女仆原生的力量、超限、万物皆为刃 | 14–39 | 只看了结构：分别是匠魂联动、Illager 拔刀剑 AI、女仆拔刀剑、Mixin 集等 |

**GitHub 侧提炼出的新写法**：

1. **SA 子类化 + 资源分支**：`SchrodingerSlashArts extends SlashArts` 重写 `doArts`，按耀魂/耐久决定代价与剑雨数量——比在本体 `doChargeAction` 外再挂事件更直接。
2. **`PerformSlashArtEvent` 门控**（`SaChargeGate`）：监听该事件，`event.getSlashArtsKey()` 只接管自己的 SA；未充能满且真正释放（`type` 为 Success/Jackpot/Super）时 `event.setComboState(SlashArtsRegistry.DRIVE_HORIZONTAL.doArts(type, user))` 替换成幻影刃并提示进度；`Fail` 不处理，避免"随手一点就提示"。
3. **注入新的按键连段**：Mixin `ComboCommands.initDefaultStandByCommands` 的 HEAD，往 `DEFAULT_STANDBY` 这个 `Map<EnumSet<InputCommand>, ResourceLocation>` 里 `put` 新组合。
4. **SA/伤害归因**：`@WrapMethod(method = "tickAction")` 包住 `ComboState.tickAction` 做"哪个刀放了哪个 SA"的统计；`LivingDamageEvent.Pre` 里 `source.getDirectEntity() instanceof EntitySlashEffect || EntityJudgementCut || EntityDrive` 且 shooter 是自己，才当作"斩击伤害"加伤。
5. **自定义实体两条路线**：
   - 继承本体实体做特化：`extends EntityJudgementCut` 并覆写 `getPotionEffects()` 返回空（去掉默认毒）；
   - 继承 `Projectile` 从零写：`BaseTickProjectile` 子类 `AreaAttackEnity`，`getAttackRange()` 随 tick 增长（`5*tick/(tick+5)`），`List<UUID> isAttack` 去重。
6. **拖尾渲染数据**：`MeteorTrail`（点列 + prev 插值 + 固定 spacing 回拉），轨迹长度只与飞行距离有关、与帧率无关。
7. **实体注册拦截**：Mixin `ServerLevel.addEntity` HEAD + `CallbackInfoReturnable<Boolean>` `setReturnValue(false)`。
8. **`UserPoseOverrider.setRot(entity, angle, true)`** 逐 tick 写姿态，可以在不改模型动画的情况下硬控持刀角度（True POWER 重写 `void_slash` 的做法）。
9. **配置化数值**：`DaemonBladeConfig.CONFIG.shadowKillSearchRadius.get()` 这类 Forge 配置读取，方便服主调参。

### 9.3 第二轮之后：还剩下什么

- 已精读：13 个（第一轮 5 + 第二轮 8~10 个，见附录「已读」列）；看过结构：约 25 个；
- 仍完全没看的开源：约 30 个，主要是工具/兼容/联动类（渲染修复、配方修复、JEI、Patchouli、拔刀皮肤、加速渲染兼容、拔刀剑 JS、超多附魔、视检、True POWER 优化、重铸2、炼金王国、尼格洛兹、SlashBladeAPI、最后战线附属包、红樱等），对"特效写法"参考价值低；
- 若后续要继续挖，优先看：`Blade-Tetra-Forged-Styles`（785 Java 的流派框架）、`The-28th-blade` 的 `SlashArtCastTracker` 与 25 个 SE、`Srelic` 的 89 个 SE 分类、`yakumoblade` 的 49 个实体/渲染器。

---

## 10. 第三轮：收尾剩余仓库 + 深挖四个高价值项目（2026-12-18）

这一轮把附录里仍为空白的开源附属全部补上：**26 个 GitHub 仓库**拉了文件树（其中 11 个挑读了源码），加上第二轮承诺深挖的 `Blade-Tetra-Forged-Styles`、`The-28th-blade`、`Srelic`、`yakumoblade`。剩余未读的基本都是工具/兼容/联动类（渲染修复、配方修复、JEI、Patchouli、拔刀皮肤、加速渲染、拔刀剑 JS 的 Java 侧等）。

### 10.1 深挖：重铸2 Recasting 2（`this-til/recasting2`，355 Java / 55 SA / 60 SE / 24 实体 / 30 Mixin）

1. **对象化 SA：`ExtendedSlashArts` 抽象基类**（`FinalSupernovaSlashArts`）——SA 不再只是"返回连招状态的函数"，而是一个带字段的对象：
   `collapseTicks=100`、`horizonStart/End`、`particleRadiusStart/End`、`effectRange`、`pullPower=0.02`、`raysPerTick=96`、`absorbRadius=2.0`、`damageRatio=4.35`、`damageFalloffStart`、`blockBreakFxPerTick`，链式 setter 配置后 `trigger(living, stack, state, renderExt, propsExt)` 在瞄准点生成 `FinalGlowBlackHoleEntity` 并播音效。`RecastingComboStateRegistry` 的注释说明 `registerExtendedSA()` 会自动创建并关联 ComboState。
   - 对比：我们现在的 SA 是 lambda + 时间线，适合轻量招式；若要做"每个 SA 自带一组可调参数 + 专属实体"的奥义，这种对象化写法更清晰。
2. **合成时 SE 继承/合并规则**（`BladeSpecialEffectInheritanceHelper`）：产出刀定义已绑定"特殊 SE"→用定义的、不继承材料刀；否则继承材料刀 SE；普通 SE 合并（同 SE 取高等级），上限 `MAX_NORMAL_SPECIAL_EFFECTS = 4`，超额优先丢弃新刀定义侧。
3. **只捕获参数、不替换方法**（`DoSlashArgsCaptureMixin`）：对 `AttackManager.doSlash` / `SakuraEnd.doSlash` 在 HEAD 把 `centerOffset/mute/colorCode` 压入 `DoSlashArgsCapture` 栈、RETURN 弹栈；handler 在 `EntitySlashEffect` 构造时读取即可拿到"本次挥刀原始参数"。比整体 `@Redirect`/重写更安全。
4. **`FinalGlowBlackHoleEntity`**：带大量可调参数的坍缩黑洞实体（24KB），`applyConfig()` 一次性写参数；`setColor(slashBladeState.getColorCode())` 继承刀色。

### 10.2 深挖：The 28th Blade（`mrqx0195/The-28th-blade`，198 Java / 15 SA / 25 SE / 12 Mixin）

**`SlashArtCastTracker`——SA 释放上下文与伤害归因系统**（最值得借鉴的一套设计）：

- `record Cast(UUID owner, long id, @Nullable ResourceLocation combo, ItemStack blade, CastPhase phase, @Nullable ArtsType artType, Set<UUID> pendingHits)`，其中 `phase` 为 `CHARGING / CONFIRMED`；整条记录用 `user.setData(AttachmentType, Optional.of(cast))` 挂在玩家身上。
- `begin()` 在开始蓄力时创建 `CHARGING` 记录；`performCharge(user, state, combo, action, successSupplier)` 包住 `doChargeAction`：先执行原 action，若 `success` 则升级为 `CONFIRMED` 并回调 `PrimordialCurse.recordCast` / `MysteryRite.onConfirmed`，并把蓄力期命中的 `pendingHits` 补结算（`hitTarget`）。
- `EntityJoinLevelEvent`：任何 `IShootable` 弹体生成时，把施法者的 `Cast` 复制到弹体数据上（`castOf(shooter)` → `setData`），弹体就"带着施法上下文"飞行。
- `LivingDamageEvent.Post`：`attributedCast(source)` 从 `source.getDirectEntity()` 读 Cast，校验 owner、`ItemStack.isSameItem(cast.blade(), 当前主手)`、cast id；`CONFIRMED` → 回调 `VoidStep.onConfirmedHit` / `Tide.onCastHit`；仍在 `CHARGING` → 把目标记入 `pendingHits`。
- `Mixin ComboState.tickAction`（`@WrapMethod`）→ `tickCombo`：玩家已不在该连招/换了刀就清空 Cast。
- `FluxBlade` SE 用 `AttackUtils.checkAndPerformSpecialEffect(user, state, seHolder, (living, state) -> ...)` 统一做"SE 存在 + 等级门槛"判断后执行回调；附加伤害用 `AttackManager.doManagedAttack(target -> target.hurt(damageSource, baseAttack*0.1F), event.getTarget(), true, true)`。
- 自定义实体特化：`EntityThaumaturgeSpellDrive extends EntityDrive`（携带 `CarrierPayload`、`Set<UUID> resumedTargets` 防止重复命中/支持续接）；`EntityThaumaturgeSpellJudgementCut extends EntityJudgementCut` 覆写 `getPotionEffects()` 返回空列表去掉默认毒。

### 10.3 深挖：异界之刃 Srelic（`dinzeer/Srelic`，220 Java / 26 SA / 89 SE）

- `SeEX` 抽象基类（22KB）：统一封装 `hasSpecialEffect(blade, id, experienceLevel)`（含 `SpecialEffect.isEffective` 等级检查）等工具，89 个 SE 都继承它，按主题分目录（`base/the_path/*` 命途系列 20 个、`Lich`、`HunterStarBreakMoon`、`GhostThunderSE` 等）。
- `PathOfAbundance`（命途·丰饶）示例：`PlayerTickEvent` 每 100 tick 给 8 格内玩家治疗 4 + 抗性 80 tick + `HAPPY_VILLAGER` 粒子；`LivingHurtEvent` 30% 概率清除自身全部负面效果并给再生。
- `BlackHolePro`：自带一套**支持多部件实体（末影龙）的射线检测**（`checkEntityIntersecting` 对 `PartEntity` 逐部件 `clip`、`internalRaycastForEntity` 先方块后实体、`AABB.expandTowards` 收窄候选）。
- `SummonSwordArtMixin`：Mixin `SummonedSwordArts.onInputChange` 在 `INVOKE getCapability` 处注入并 `ci.cancel()`，对特定刀把"召唤剑输入"整段替换成 `Drive.doSlash(sender, 90, 90, ZERO, false, 0.8f, 4f)`。

### 10.4 深挖：幻想之刃 yakumoblade（`yakumov/slashblade-yakumoblade`，195 Java / 40 SA / 41 SE / 49 实体 / 23 渲染类）

- `MagicCircleEntity`（抽象 `Projectile`）：`setXRot(90)` 平铺、`rotationAngle/prevRotationAngle` 每 tick +10°、`getRenderRotation(partialTicks)` 最短路径插值、`doEffect()` 交子类、`LIFE_TIME` 走 `SynchedEntityData`。
- `SlashEffectMixin`：按 SE（`YaSe.SwordArtOnCrow` / `SwordArtOnDMC` 等）在 `SlashEffectRenderer.render*` HEAD 切到 `BigWriteRender` / `FastStyleSlashEffectRender` 并 `ci.cancel()`；另有 `DriveRenderMixin`、`JudentCutMixin` 同套路。
- `FeverJudgementCut`：自定义 `FeverJudgementCutEntity`，先检查 SE（`Yamato`），不满足则把刀的 SA 改回内置次元斩并返回 null（**SA 按刀/SE 降级**的写法）。
- 渲染器清单（`client/renderer`）：`FeverJudgementCutRenderer`、`LargeDriveRenderer`、`TheStringSlashRender`、`BigWriteRender`、`FastStyleDriveRender`、`FastStyleJudgementCut`、`BlackSlashRender`、`FoxFlowerRender`、`DragonHexGramRender` 等 20+ 个——每个自定义实体配一个独立渲染器，风格化很强。

### 10.5 其余第三轮挑读的附属

| 附属 | 仓库 | 特色写法 |
|---|---|---|
| 尼格洛兹·旧日重铸 | xianyuwee/NegoreRouse-1.20.1 | `AbsolutePower` SE：伤害触发概率 = 伤害量/100，生成"复刻触发刀建模"的幻影刃实体（最多 3 把，满则只刷新寿命，寿命 `min(40+5×力量, 300)`，目标死后飞回环绕，末影龙归并到本体，`NRConfig` 控制副手是否可激活）；`EntityCountableSwords` 溢出伤害连锁剑（`isChainSword` 防递归 + 跳过同源目标时必须 `advancePierceForSkippedHit()` 否则单 tick 死循环）；`CosmicLine` 按 rank 生成 3/5/7/9 道爪形 `EntityLineDrive`；`SpecialEffectTooltipMixin` 改 SE 提示 |
| 炼金王国 | StarCarefree/Alchemy_Kingdom | `SpecialEffectEx` 封装（`hasSpecialEffect` / `hasSpecialEffect2` 含等级 / `hurtEventHandle(event, (player,target)->…)` / `getPlayerDamage`）；`ShivaDance` 等 14 个 SA 各配独立 `Projectile` 实体（`LIFE` 同步参数、粒子圆环辅助 `sendParticleCircleN`） |
| 拔刀剑 JS | mrqx0195/slashblade-js | KubeJS 集成：`CustomSpecialEffect extends SpecialEffect` + `BuilderBase` 让脚本注册 SE（requestLevel/isCopiable/isRemovable 可配）；把本体 20+ 事件全部包成 `SlashBladeEventJS` 供脚本监听；`ComboStateBuilderJS`/`SlashArtBuilder` 脚本造 SA |
| 车万女仆：真正的力量 | mrqx0195/true-power-of-maid | 女仆 AI 用 `BehaviorBuilder` 写 `MaidSlashBladeAttack`（每 4 tick 判定），`DoSlashEvent` 里识别 `EntityMaid` + 饰品 bauble 后复制一次 `ubwDoSlash`；证明任意 Mob 都能靠 `DoSlashEvent`/`ISlashBladeEntity` 接入拔刀剑招式 |
| 超多附魔增效 | mrqx0195/MoreSlashBladeEnchantmentEffect | `MixinEnchantmentHelper.getEnchantmentLevel` RETURN：扩展附魔若不在当前槽位，则从刀状态读取并叠加等级（让刀上附魔在副手/非手持槽也生效） |
| 连携攻击 | Tonywww2/SlashBlade-TwinAttack | `SlashBladeEvent.HitEvent` 里临时 `swapHands` 用副手再打一次，黑名单属性（SweepingDamageRatio/RankDamageBonus/SlashBladeDamageScale/Weapon modifier）防重复加成 |
| 电力工具 METS_Blade | xssfww/METS_Blade | `BloodInnovationSA`：`count = min(16 + refine*2, 64)`，伤害按目标最大生命/2 + 基础攻击 + (附魔+强化+rank) 系数，双色交替 8262676/10040372，用 `SummonedSwordArts.getInstance().findTarget` 找目标 |
| SlashNouveau | mumu17-git/SlashNouveau | `EntityDriveMixin.onHitEntity` HEAD 在命中前按"手持刀 + 模式"执行 `ProjectileEntityHitAction`（法术联动）；`LivingEntityMixin.tick` 把 Ars Nouveau 魔力转耀魂 |
| 百构流派 | Bluelgin/Blade-Tetra-Forged-Styles | `ModComboStates` 的 `copyAttack(原状态, 自定义 next, 结束状态, 帧, …)`：复制本体连招攻击时间线、只替换转移关系；`@Redirect` `ComboState.tickAction` 里的 `Consumer.accept` 给每个"流派"独立时间线；`PortableFusionBladeStateMixin` 等 44 个 Mixin |
| 拔刀剑 API | WoZhiZhan/SlashBladeAPI | 11 个类的极简 API：`RegisterBladeModel`、`RegisterToCreativeTab`、`BaseBladeItem`、`RecipeHelper`、`RuntimeRecipeManager`、`CreativeTabAPI`、`NetworkHandler` |
| 视检 / 拔刀皮肤 / Patchouli / 超限 / 万物皆为刃 / 女仆原生的力量 / Slash Illager / 最后战线附属包 / 红樱 / 加速渲染兼容 / 更容易的耀魂 / 骐骥 / 配方修复 / 渲染修复 / 重铸2 以外的小仓库 | 见附录 | 只看了文件树：分别是调试工具、皮肤渲染、图鉴联动、Mixin 集、Illager AI、附属包、空仓库、渲染优化等 |

**第三轮新写法小结（增量）**：
- 对象化 SA（`ExtendedSlashArts` 带参数字段 + `trigger`）；
- SA 释放上下文 `Cast` 记录 + 弹体携带上下文 + `LivingDamageEvent.Post` 归因 + `Mixin ComboState.tickAction` 清理；
- `@Redirect Consumer.accept`（细粒度包裹 tickAction，比 `@WrapMethod` 侵入更小）；
- `copyAttack` 复制本体连招时间线只改转移（做"流派/换皮连招"）；
- 合成继承 SE 的合并规则（上限 4、同名取高、定义侧让位）；
- 多部件实体射线检测 + 穿透跳过计数防死循环 + 溢出伤害连锁（`isChainSword` 防递归）；
- 以"伤害量/100"作为触发概率、以 rank/强化/附魔决定数量与伤害的数值设计；
- `SpecialEffectEx`/`SeEX` 这类 SE 基类封装（能力检查 + 等级门槛 + 事件回调助手）；
- KubeJS 脚本化注册 SE/SA 的思路（把事件包装成脚本事件）。

---

## 8. 全量清单（2026-12-18 全量扫描 mcmod 页面）

页面「依赖拔刀剑：重锋的 Mod」实际列出 **105 个附属**，另有「联动的 Mod」7 个，共 112 条 class 链接。逐个抓取 105 个附属页面后的统计：

- 标记「开源」：**69** 个；有 GitHub 仓库：56 个（去重后 59 个仓库）；仅 Gitee 等其它仓库：24 个；没有任何仓库链接：25 个。
- 第一轮（GitHub 搜索驱动）真正**精读过源码**的列表内附属只有 5 个：SlashExpansion、雫拔刀剑（Shizuku-Blade）、丛雨丸（含 1.21.1 移植版）、墨染琴弦的拔刀剑核心、终焉藏剑阁（Finale Blade Sanctum）；另有 1 个不在列表内的开发模板 BladeDevTemplate；另外约 10 个只拉过文件树/元数据（表中「看过结构」）。
- 也就是说：69 个开源附属里还有约 64 个没精读，其中 24 个是 Gitee 仓库（以 dinzeer 的为主），第一轮完全没覆盖。

| # | 附属 | 开源 | 仓库 | 许可证 | 已读 |
|---|---|---|---|---|---|

> 已读标记：`精读` = 第一轮精读；`看过结构` = 第一轮只看树；`精读(二轮)` / `看过结构(二轮)` = 第二轮（2026-12-18）补充。第二轮明细见第 9 节，第三轮见第 10 节。

| 1 | [AK] 炼金王国 (Alchemy Kingdom) | 是 | StarCarefree/Alchemy_Kingdom | NOASSERTION | 精读(三轮) |
| 2 | [ASB] 万物皆为刃 (Anything SlashBlade) | 是 | Arcomit/anythingslashblade | LGPL-2.1 | 看过结构(二轮) |
| 3 | [B.BRE] 神鸟之刃·棘羽毕方 (GodBirdReborn) | 是 | gitee:dinzeer/god-bird | - | 看过结构(二轮) |
| 4 | [BC] 混乱处刑 (Blade of Chaos) | 是 | gitee:dinzeer/the-blade-of-chaos49 | - | 精读(二轮) |
| 5 | [BTFS] 拔刀剑：百构流派 (Blade Tetra: Forged Styles) | 是 | Bluelgin/Blade-Tetra-Forged-Styles | MIT | 精读(三轮) |
| 6 | [CLB] 重锋:cia出如llo (CialloBlade) | 是 | gitee:dinzeer/ciallo-blade | - | 看过结构(二轮) |
| 7 | [FBER] 狐月刀改·重生 (FoxBladeExtraRe) | 是 | gitee:dinzeer/foxextra | - | 看过结构(二轮) |
| 8 | [FBS] 拔刀剑：终焉藏剑阁 (SlashBlade: Finale Blade Sanctum) | 是 | RLlufee/AnnihilationBladeEX | GPL-3.0 | 精读 |
| 9 | [FD] 幻想塑愿 (Fantasy Desire) | 是 | FD-FantasyDesire/FantasyDesire_1.20.1 | NOASSERTION | 看过结构 |
| 10 | [FRS] 同调造物·所罗门 (Fabrica Resonantis: Shelomoh) | 是 | gitee:dinzeer/resonantis-shelomoh | - | 精读(二轮) |
| 11 | [GUITU] 拔刀剑：归途 (SlashBlade: Return Journey) | 是 | FreeParting/SlashBlade-Return-Journey | GPL-3.0 | 看过结构(二轮) |
| 12 | [HBU] 心之所向非官方版 (HeartBladeUnOffical) | 是 | gitee:dinzeer/HeartBladeUnoffical | - | 看过结构 |
| 13 | [LSP] 致命拔刀计划 (Lethal Steel Project) | 是 | roylinglrl/LethalSteelProject | NOASSERTION | 精读(二轮) |
| 14 | [MSB] 拔刀剑：丛雨丸 (Slashblade Murasame) | 是 | seliaYYDS/Slashblade-Murasame | MIT | 精读 |
| 15 | [MSBEEE] 超多附魔增效 (More SlashBlade Ex Enchantment Effects) | 是 | mrqx0195/MoreSlashBladeEnchantmentEffect | MIT | 精读(三轮) |
| 16 | [PE] 伪格雷普终境之刃·终境破晓 (Pseudo-Edge: Dawnbreaker) | 是 | gitee:dinzeer/pseudoedge_break_dawn | - | 看过结构(二轮) |
| 17 | [PL] 原初 (Primeval) | 是 | tianyi1234567/primeval | NOASSERTION | 精读(二轮) |
| 18 | [PN] 尼格洛兹·旧日重铸/尼格洛兹·万神重归 (Prinegorerouse) | 是 | xianyuwee/NegoreRouse-1.20.1 | NOASSERTION | 精读(三轮) |
| 19 | [PRS] 炼金重铸计划·七罪新约 (Project Saligia Reborn) | 是 | gitee:dinzeer/project-saligia-reborn | - | 看过结构(二轮) |
| 20 | [RB] 无锋道 (Rough Blade) | 是 | catmoon233/RoughBlade | - | 精读(二轮) |
| 21 | [SBI] 拔刀剑：视检 (SlashBlade Inspect) | 是 | Moflop/SlashBladeInspect | MIT | 看过结构(三轮) |
| 22 | [SBJS] 拔刀剑 JS (SlashBlade JS) | 是 | mrqx0195/slashblade-js | MIT | 精读(三轮) |
| 23 | [SBLC] SEAC拔刀剑附属 旧梦重铸 (Slashblade Legacy Compat / SlashBlade Reborn) | 是 | rianfalltwilight-lab/seac-slashblade-old-dream-reforged | NOASSERTION | 看过结构 |
| 24 | [SBS] 拔刀皮肤 (SlashBlade Skin) | 是 | mrqx0195/slashblade-skin | MIT | 看过结构(三轮) |
| 25 | [SBT] SlashBladeTetra | 是 | yiran1457/SlashBladeTetra | NOASSERTION | 看过结构(二轮) |
| 26 | [SBUUE] 拔刀剑重锋—一点也不极端的拓展 (SlashBladeUnUnExtremeAddon) | 是 | gitee:dinzeer/slash-blade-un-un-extreme-addon | - | 看过结构(二轮) |
| 27 | [SD] 繁星枯朽 (Stellar Decay) | 是 | gitee:dinzeer/StellerDancy | - | 精读(二轮) |
| 28 | [SDER] 拔刀剑：双刃重铸 (SlashBlade: Double Edged Reforged) | 是 | gitee:cloudyplayer/DoubleEdgedReforged | - | 看过结构(二轮) |
| 29 | [SJAP] 拔刀剑日系附属包 (SlashBlade Japanese Addon Pack) | 是 | 0999312/SlashBlade-Japanese-Addon-Pack-Reshaped | MIT | 看过结构 |
| 30 | [SJAPA] 拔刀剑·日系附属·扩展包 (SJAPA·The SlashBlade EXtra) | 是 | gitee:dinzeer/sjap-adder | - | 看过结构 |
| 31 | [SM] 拔刀生物 (SlashBlade Mobs) | 是 | mrqx0195/SlashBlade-Mobs | MIT | 精读(二轮) |
| 32 | [SR] 游戏扩增·异界之刃 (SlashBladeGameRelic) | 是 | gitee:dinzeer/Srelic | - | 精读(二轮) |
| 33 | [SREF] 拔刀剑：合成表错乱修复补丁 (SlashBlade Resharped Recipe Fix) | 是 | RLlufee/slashblade_resharped_Recipe_fix | MIT | 看过结构(三轮) |
| 34 | [SRRP] 拔刀剑：重锋 渲染修复补丁 (SlashBlade Resharped RenderFix Patch) | 是 | HappyRespawnanchor/Resharped-RenderFix-Patch | MIT-0 | 看过结构(三轮) |
| 35 | [SS] 拔刀剑：布景之杖 (Slashblade: Scenery Staff) | 是 | congyumeow/scenery-blade | MIT | 精读(二轮) |
| 36 | [STA] 拔刀剑：连携攻击 (SlashBlade Twin Attack) | 是 | Tonywww2/SlashBlade-TwinAttack | NOASSERTION | 精读(三轮) |
| 37 | [SUA] 拔刀剑实用扩展 (Slashbalde Useful Addon) | 是 | gitee:dinzeer/slashbalde_useful_addon | - | 看过结构 |
| 38 | [TCPL] 拔刀剑：最后战线附属包 (SlashBlade: The End Battle Line Addon) | 是 | EverlaPrismerAya/TEBLSlashBlades | MIT | 看过结构(二轮) |
| 39 | [TLS] 最后的太刀匠人 (The Last Smith) | 是 | 0999312/The-Last-Smith | MIT | 看过结构 |
| 40 | [TTEB] The 28th Blade | 是 | mrqx0195/The-28th-blade | MIT | 精读(二轮) |
| 41 | [UBD] 骐骥刀剑风云 (Blades Derby) | 是 | 0999312/Blades-Derby | MIT | 看过结构(三轮) |
| 42 | [YA] 幻想之刃 (yakumoblade) | 是 | gitee:yakumov/slashblade-yakumoblade | - | 精读(二轮) |
| 43 | Slash Illager | 是 | baguchan/SlashIllager | MIT | 看过结构(二轮) |
| 44 | SlashBlade Patchouli | 是 | mrqx0195/Slashblade-Patchouli | MIT | 看过结构(三轮) |
| 45 | SlashBladeAPI | 是 | WoZhiZhan/SlashBladeAPI | Apache-2.0 | 看过结构(三轮) |
| 46 | SlashExpansion | 是 | lisheng233/SlashExpansion | GPL-3.0 | 精读 |
| 47 | True POWER: Optimization | 是 | mrqx0195/true_power_optimization | MIT | 看过结构(三轮) |
| 48 | 刀绘卷 (SlashBlade: Egotachi) | 是 | gitee:dinzeer/slash-blade-egotachi | - | 看过结构(二轮) |
| 49 | 墨染琴弦的拔刀剑核心 (mrqx's Slashblade Core) | 是 | mrqx0195/mrqx-s-Slashblade-Core | MIT | 精读 |
| 50 | 巴鲁蒙格重生 (BalmungReborn) | 是 | gitee:dinzeer/balmung | - | 看过结构(二轮) |
| 51 | 御神狐之刃 (The God Fox Reborn) | 是 | gitee:dinzeer/godfox | - | 看过结构(二轮) |
| 52 | 拔刀剑重锋 · 山樱之刃 (SlashBlade Resharped: Yamazakura) | 是 | gitee:dinzeer/slash-blade-resharped-yamazakura | - | 精读(二轮) |
| 53 | 拔刀剑：加速渲染兼容 (SlashBlade: AcceleratedRendering) | 是 | Arcomit/AcceleratedBlade | LGPL-2.1 | 看过结构(三轮) |
| 54 | 斩无不断2 (Ka Blades 2) | 是 | WJXhhh/KaBlade | MPL-2.0 | 看过结构 |
| 55 | 星源拔刀剑 (Star Source Blade) | 是 | WoZhiZhan/Star-Source-Blade | - | 精读(二轮) |
| 56 | 更容易的耀魂碎片获取 (easier proud soul acquisition) | 是 | Arcsea/Easier-Proud-Soul-acquisition | NOASSERTION | 看过结构(三轮) |
| 57 | 湮灭之刃 (AnnihilationBlade) | 是 | Arcsea/AnnihilationBlade | NOASSERTION | 精读(二轮) |
| 58 | 炼狱真红之刃 (SlashBlade: Shinku And Blood Katana) | 是 | gitee:dinzeer/shinku-and-blood-katana | - | 看过结构(二轮) |
| 59 | 真正的力量 (True POWER) | 是 | mrqx0195/true-power | MIT | 精读(二轮) |
| 60 | 红樱 (redtassel) | 是 | ultraALPHAultra/ALPHA | GPL-3.0 | 看过结构(二轮) |
| 61 | 纯银星 (SilverStar) | 是 | YzchNothing/silverstar | NOASSERTION | 精读(二轮) |
| 62 | 荧光惊异 (SlashBlade:AmazingShining) | 是 | gitee:dinzeer/SlashBladeAmazingShine | - | 看过结构(二轮) |
| 63 | 超限 (Surpass) | 是 | Arcomit/surpass | GPL-3.0 | 看过结构(二轮) |
| 64 | 车万女仆：原生的力量 (TLM: Native POWER) | 是 | astro-jingtao/native-power-of-maid | GPL-3.0 | 看过结构(二轮) |
| 65 | 车万女仆：真正的力量 (TLM: True POWER) | 是 | mrqx0195/true-power-of-maid | MIT | 精读(三轮) |
| 66 | 近距长兵·重解 (SlashBlade: ColseWeaponInSystem) | 是 | gitee:dinzeer/slash-blade-colse-weapon-in-system | - | 看过结构(二轮) |
| 67 | 重铸2 (Recasting 2) | 是 | this-til/recasting2 | NOASSERTION | 精读(三轮) |
| 68 | 重锋：施魔更哥 (SlashBlade Resharped: I need more Enchantment!!!) | 是 | mrqx0195/SlashBlade-Resharped-I-need-more-enchantment | GPL-3.0 | 看过结构 |
| 69 | 雫拔刀剑 (ShizukuBlade) | 是 | BBuWan22/Shizuku-Blade | LGPL-3.0 | 精读 |
| 70 | [BFW] 锻刀工坊 (Blade Forge Workshop) | 否 | JihanFudan/BladeForgeWorkshop | - | 看过结构(三轮) |
| 71 | [EB] EldenBlade: Rivers of Blood | 否 | Kunassen/EldenBlade | - | 看过结构(三轮) |
| 72 | [HF] 拔刀剑：灼霜 (Slashblade Hoarfrost) | 否 | - | - |  |
| 73 | [IE] 绮梦真我 (Illusory Essence) | 否 | gitee:dinzeer/illusory_essence | - |  |
| 74 | [JCRC] 只是连击优化 (Just Combo Refine) | 否 | - | - |  |
| 75 | [JSB] JEI拔刀剑 (JEI SlashBlade) | 否 | yiran1457/JEI_SlashBlade | NOASSERTION | 看过结构(三轮) |
| 76 | [LB] 传世之刃 (LegendBlade) | 否 | gitee:dinzeer/lengendblade | - |  |
| 77 | [LBR] 遗忘之刃重生 (LostBladeReborn) | 否 | - | - |  |
| 78 | [METS_Blade] 拔刀剑：更多电力工具 (MoreElectricTools Blade) | 否 | xssfww/METS_Blade | - | 精读(三轮) |
| 79 | [QR] 快捷锻刀 (Quick Refine) | 否 | - | - |  |
| 80 | [SISB] 奇点迭代：拔刀剑联动 (Singularity Iteration × SlashBlade Integration) | 否 | rianfalltwilight-lab/scex-mets-electric-slashblade | NOASSERTION | 看过结构(三轮) |
| 81 | [SRIDR] 拔刀剑锻造增伤改革 (SlashBlade Refine Increased Damage Reform) | 否 | - | - |  |
| 82 | [SV] 重型化拔刀剑 (SlashBlade Heavy Weapon) | 否 | - | - |  |
| 83 | Slash Nouveau | 否 | mumu17-git/SlashNouveau | - | 精读(三轮) |
| 84 | SLB | 否 | XiaoyuLack/SLB | - | 看过结构(三轮) |
| 85 | 剑匣 (SlashBlade Casket) | 否 | - | - |  |
| 86 | 动物园拔刀剑 (SlashBlade: The Zoo) | 否 | - | - |  |
| 87 | 卫道士的拔刀剑 (Vindicator's SlashBlade) | 否 | VillagerLE/Vindicator-s-SlashBlade | NOASSERTION | 看过结构(三轮) |
| 88 | 左键拔刀剑 (SlashBlade Left Click) | 否 | - | - |  |
| 89 | 异兽兵录 (BestiaryBlades) | 否 | - | - |  |
| 90 | 快刀无感/快到无感 (The knife fast) | 否 | - | - |  |
| 91 | 拔刀剑编辑器 | 否 | - | - |  |
| 92 | 拔刀剑：养成扩展 (Slashblade: Progression) | 否 | - | - |  |
| 93 | 拔刀剑：匠魂 (SlashBlade: Tinkers) | 否 | - | - |  |
| 94 | 拔刀剑：模型预热 (SlashBlade Model WarmUp) | 否 | - | - |  |
| 95 | 拔刀剑：绯樱朝露切 (SlashBlade Sakura) | 否 | - | - |  |
| 96 | 拔刀剑：迟来的礼物 (SlashBlade:A Belated Gift) | 否 | - | - |  |
| 97 | 拔刀剑：雪蚀绽霜 (SlashBlade: Frostbite Snowbloom) | 否 | - | - |  |
| 98 | 拔刀剑：高频刀 (SlashBlade: HF Blade) | 否 | 0999312/energyblade | - | 看过结构(三轮) |
| 99 | 拟态-重置版 (Mimetic) | 否 | - | - |  |
| 100 | 斩妖刀 (Zhan Yao Blade) | 否 | - | - |  |
| 101 | 星翼幻想：拔刀剑 (SlashBlade:StarFantasy) | 否 | - | - |  |
| 102 | 灭却之日 (Slashblade: Extinction Day) | 否 | - | - |  |
| 103 | 神刀 (GodBlade) | 否 | - | - |  |
| 104 | 自定义拔刀剑 (Custom Slash Blade) | 否 | - | - |  |
| 105 | 车万女仆：拔刀之招 (TLM: DangDang) | 否 | - | - |  |

**联动的 Mod（非拔刀剑附属，7 个）**：

> 说明：开源标记与仓库链接取自各附属的 mcmod 页面（`link.mcmod.cn` 跳转解码），许可证取自 GitHub API；`NOASSERTION` 表示有 LICENSE 文件但 GitHub 未识别出标准协议，`-` 表示未识别到或为 Gitee 仓库。一个附属可能有多个仓库链接，表中只列第一个。
