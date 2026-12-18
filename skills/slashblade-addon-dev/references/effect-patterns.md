# 拔刀剑附属「特效写法」手册

> 来源：对 mcmod「依赖拔刀剑：重锋的 Mod」中 69 个开源附属的调研（29 个精读源码，40 个看过结构），
> 以及在本仓库（霜月拔刀剑，1.21.1 NeoForge）上实装 SA 的经验。**只借鉴思路，不抄代码**（许可证见文末）。
> 具体仓库/文件定位见 `references/addon-catalog.md`；完整调研笔记见 `references/research-notes-full.md`。

---

## 0. 先选写法：决策表

| 想做的事 | 首选写法 | 参考 |
|---|---|---|
| 加一把纯数据刀 | `data/<modid>/slashblade/named_blades/*.json` + `recipe/*.json` + lang | api 笔记 §3 |
| 轻量自创 SA（几段斩击、固定节奏） | 一个 `ComboState` + `TimeLineTickAction`，`SlashArts` lambda 指向它 | §1.1 |
| 奥义级 SA（带可调参数 + 专属实体） | SA 子类化 `SlashArts` 重写 `doArts`，或 `ExtendedSlashArts` 式对象化（`trigger(...)` + 字段） | §1.2 / §1.3 |
| 短促「按下即发」的快招 | 短帧 `startAndEnd(1100,1122)` + `.clickAction(...)` + `nextOfTimeout` 接现成收招状态 | §1.4 |
| SA 冷却 / 充能 / 资源门槛 | 监听 `PerformSlashArtEvent`，不够条件就 `event.setComboState(内置SA.doArts(type,user))` | §3.1 |
| 多段 / 延迟 / 持续领域 | `ServerTickEvent + Map<UUID, State>`；或纯 `Entity` 领域实体 | §4 |
| 环绕剑 / 剑雨 / 次元斩 | 复用本体 `EntitySpiralSwords` / `EntityDrive` / `EntitySlashEffect` / `EntityJudgementCut` | §5 |
| 新的飞行道具 / 法阵 / 视觉实体 | 继承 `EntityAbstractSummonedSword` 或 `Projectile` / `Entity` | §6 |
| 新的粒子 | `ParticleOptions` + `ParticleType` + 客户端 `TextureSheetParticle` 子类 | §7 |
| 镜头震动 / 闪光 / 暗角 | 自定义 payload → 客户端 `ViewportEvent.ComputeCameraAngles` / `RenderGuiEvent` | §8 |
| 后处理 / 残影 / 拖尾 | PostChain、CPU 捕获模型顶点、固定间距轨迹点列 | §9 |
| 刀的特殊效果（SE） | `SpecialEffect` 子类 + 注册 + 刀 JSON `special_effects` | §10 |
| 需要改本体行为 | Mixin（`ComboState.tickAction`、`SlashEffectRenderer`、`ComboCommands`、`EntitySlashEffect.tick` 等） | §11 |
| 按 SA 触发 SE / 统计 / 归因 | `Cast` 上下文记录 + 弹体携带 + `LivingDamageEvent.Post` 归因 | §3.2 |

---

## 1. SA 的四种组织方式

### 1.1 薄壳 ComboState + 时间线（最常用，我们当前做法）

- `SlashArts`（注册表 `slashblade:slash_arts`）只是 `Function<LivingEntity, ResourceLocation>`：按什么情况进入哪个连招状态；
  可配 `setProudSoulCost(n)`、`setComboStateJust(...)`（Just 时机分支）、`setComboStateSuper(...)`（超限分支）。
- `ComboState`（注册表 `slashblade:combo_state`）才是逻辑：`startAndEnd(起帧, 止帧)`、`priority(50)`、`speed`、`motionLoc`（默认 `DefaultResources.ExMotionLocation` = `combostate/motion.vmd`）、
  `next(TimeoutNext.buildFromFrame(n, → none))`（n tick 后点击可取消）、`nextOfTimeout(→ none)`、
  `addTickAction(TimeLineTickAction.getBuilder().put(tick, user -> ...).build())`、`addHitEffect(StunManager::setStun)`、`rotationKeyframe(tick, deg)`。
- 大附属会拆出独立招式类：ComboState 只写 `.put(3, e -> XxxSlash.doSlash(e, damage))`，逻辑放在 `specialattack/` 包里（SlashExpansion、Skydeity、Finale、Shizuku 均如此）。
- 收刀子状态：`nextOfTimeout → <modid>:xxx_end`，end 状态 tick 0 播 `AttackManager::playQuickSheathSoundAction`，并 `.releaseAction(ComboState::releaseActionQuickCharge)`。

### 1.2 SA 子类化，重写 `doArts(type, user)`（Star-Source `SchrodingerSlashArts`、scenery `ErosionDomainSA`）

```java
public class XxxSA extends SlashArts {
    public XxxSA() { super(e -> XxxStates.XXX.getId()); }
    @Override public ResourceLocation doArts(ArtsType type, LivingEntity user) {
        // 自扣耀魂/耐久、按概率分支、额外生成剑雨、预置场地……
        return super.doArts(type, user);
    }
    public static ComboState createComboState() { return ComboState.Builder.newInstance()...build(); } // 编排归 SA 自己管
}
```
适合「释放瞬间要做副作用」或「一个 SA 有多个变体分支」。`doArts` 在 `doChargeAction` 判定阶段就会被调用，副作用要幂等。

### 1.3 对象化 SA：`ExtendedSlashArts`（recasting2）

SA 变成带字段的对象：`collapseTicks`、`pullPower`、`raysPerTick`、`damageRatio`… 链式 setter，`trigger(living, stack, state, renderExt, propsExt)` 生成专属实体；注册器 `registerExtendedSA` 自动创建并关联 ComboState。
适合「每个 SA 自带一组可调参数 + 一个专属实体（黑洞、领域…）」的奥义。

### 1.4 短帧 + `clickAction`（BladeDevTemplate）

```java
.startAndEnd(1100, 1122).priority(50)
.next(ComboState.TimeoutNext.buildFromFrame(5, e -> SlashBlade.prefix("none")))
.nextOfTimeout(e -> SlashBlade.prefix("aerial_rave_a1_end"))
.clickAction(TemplateSa::doSpecialAttack)
.addTickAction(UserPoseOverrider::resetRot)
```
适合「右键一按即出、不拖泥带水」的快招；`nextOfTimeout` 直接接本体现成收招状态。

---

## 2. ComboState 细节技巧

- **`TimeLineTickAction`** 用玩家 persistentData 的 `slashblade.lastProcessedTick` 逐 tick 触发；`updateComboSeq` 会清掉它，所以进入状态即从 tick 0 开始。
- **`rotationKeyframe(tick, deg)`** 控制玩家模型持刀朝向（如回旋斩 72°→360°→0°）；**`UserPoseOverrider.setRot(entity, deg, true)`** 可逐 tick 硬控持刀角度（True POWER 重写 `void_slash` 的做法）。
- **`UserPoseOverrider::resetRot`** 放进 tickAction 可防姿态残留。
- **`next` vs `nextOfTimeout`**：`next` 在玩家点击/推进连招时求值（`TimeoutNext.buildFromFrame(n, ...)` = n tick 前点击保持当前状态、之后点击跳走）；`nextOfTimeout` 在帧时长耗尽（`getTimeoutMS = ms(|end-start|/speed) + timeout`）后跳转。
- **`priority` 必须小于当前状态**（`none/standby` 默认 1000），SA 状态惯例用 50；否则 `doChargeAction` 不会切换过去。
- **`releaseAction(ComboState::releaseActionQuickCharge)`** 给收招状态用：在极短时间内松开可判定 Jackpot（Just）。
- **注入新的按键连段**：Mixin `ComboCommands.initDefaultStandByCommands` HEAD，往 `DEFAULT_STANDBY`（`Map<EnumSet<InputCommand>, ResourceLocation>`）`put` 新组合，如 `EnumSet.of(InputCommand.L_DOWN, InputCommand.R_CLICK) → 自定义状态`（RoughBlade）。
- **复制本体连招只改转移**：`copyAttack(ComboStateRegistry.COMBO_C, 自定义next, 结束状态, 帧, …)` 复用本体的攻击时间线（Blade-Tetra `ModComboStates`）。
- **`@Redirect` `Consumer.accept`** 包住 `ComboState.tickAction` 可做「每流派独立时间线、每帧一次执行」（Blade-Tetra `PortableFusionComboTickMixin`）；`@WrapMethod` 则适合「进入/退出状态时记账」（28th Blade）。

---

## 3. SA 门控、上下文与归因

### 3.1 `PerformSlashArtEvent` 做充能/冷却门控（scenery `SaChargeGate`）

```java
@SubscribeEvent
public static void onPerform(SlashBladeEvent.PerformSlashArtEvent event) {
    // 只接管自己的 SA：event.getSlashBladeState().getSlashArtsKey()
    ArtsType type = event.getType();
    boolean released = type == ArtsType.Success || type == ArtsType.Jackpot || type == ArtsType.Super; // Fail 静默
    if (!released) return;
    if (!chargeFull(player)) {
        event.setComboState(SlashArtsRegistry.DRIVE_HORIZONTAL.get().doArts(type, player)); // 换成内置幻影刃
        player.displayClientMessage(进度提示, true);
    }
}
```
要点：本体 `doChargeAction` 无论蓄力够不够都会发事件，`Fail` 时 `doArts` 返回 `NONE`、剑技不会生成——所以只在 Success/Jackpot/Super 时替换与提示。

### 3.2 SA 施法上下文 `Cast` 与伤害归因（28th Blade `SlashArtCastTracker`）

最完整的「按 SA 触发 SE / 统计 / 加成」骨架：

1. `record Cast(UUID owner, long id, ResourceLocation combo, ItemStack blade, CastPhase phase, ArtsType artType, Set<UUID> pendingHits)`，`phase ∈ {CHARGING, CONFIRMED}`，存在玩家 Attachment（1.21.1：`AttachmentType` + `user.setData`）。
2. `performCharge(user, state, combo, action, successSupplier)` 包住蓄力释放：action 后若 success 则升为 `CONFIRMED`，补结算蓄力期命中的 `pendingHits`。
3. `EntityJoinLevelEvent`：任何 `IShootable` 弹体生成时把施法者的 Cast 复制到弹体数据上（`castOf(shooter)` → `setData`）。
4. `LivingDamageEvent.Post`：`source.getDirectEntity()` 读 Cast，校验 owner / `ItemStack.isSameItem(cast.blade(), 主手)` / cast id；`CONFIRMED` 走命中回调，`CHARGING` 则把目标记入 `pendingHits`。
5. Mixin `ComboState.tickAction`：玩家已不在该连招 / 换刀 → 清空 Cast。

简化版（不建 Cast 系统）：`LivingDamageEvent.Pre` 里判断 `source.getDirectEntity() instanceof EntitySlashEffect || EntityJudgementCut || EntityDrive` 且 shooter == 玩家，即「斩击伤害」，据此加伤（`event.setNewDamage(...)`，28th `PrimordialCurse`）。

### 3.3 SA 使用统计

`@WrapMethod(method = "tickAction")` 或 `@Redirect Consumer.accept` 包 `ComboState.tickAction`，用「当前 comboSeq 对应的 ComboState」反查是哪个状态/哪把刀在放招（`SlashArtCastTracker.tickCombo`、`SlashArtCastTracker.performCharge`）。

---

## 4. 持续型 / 领域型效果

### 4.1 `ServerTickEvent + Map<UUID, State>`（Shizuku `TornadoSlash`、`TsubameGaeshi`）

- 施放时把 `record Data(Vec3 center, float damage, int tick, int angle, …)` 放进 `ConcurrentHashMap<UUID, Data>` 并播一次音效；
- `onPlayerTick`：`tick++`，`tick % 5 == 0` 做拉拽（朝中心 `setDeltaMovement`，距离衰减 + 少量上抛）/ 周期伤害（`hurt(level.damageSources().playerAttack(player), dmg)`）/ 粒子，`tick % 20 == 0` 变调播音，到 `duration` 做终结爆发并移除；
- 结束/玩家下线/服务器停止时清理表（`ServerStoppingEvent`、`PlayerLoggedOutEvent`）。
- 优点：不需要自定义实体，服务端可完整模拟验证；缺点是脱离后不可见、不持久。

### 4.2 纯 `Entity` 领域实体（scenery `ErosionDomainEntity`）

- `extends Entity`，`noPhysics = true`，`DURATION_TICKS = 600`，每 20 tick 扫 `AABB.inflate(RADIUS)` 做伤害，客户端由 `ErosionDomainRenderer` 画光圈；
- **`RADIUS` 常量必须伤害判定与渲染共用**（否则「打到 10 格、看着 8 格」）；
- 领域唯一性用「玩家 persistentData 存上一个领域 UUID」判断，不靠扫描附近实体；
- 配合 SA：`ErosionDomainSA.createComboState()` 的 tick 0 生成领域实体。

### 4.3 扩散环 AoE（chaos49 `AuraRingEntity`）

`extends Projectile`，同步参数 `MAX_SCALE / LIFE_TIME / DAMAGE / COLOR`，`damageDone` 保证一次性伤害，客户端渲染器按 tick 放大环。

### 4.4 延迟调度（dinzeer `WaitingTick.schedule(tick, runnable)`）

自建延迟任务队列（可换成 `level.getServer().tell(new TickTask(...))` 或 `ScheduledTick` 风格）；`ThousandShadowKill` 用它做「对每个目标每 2 tick 闪现斩一次」的多目标处决，并用 `player.getCooldowns().addCooldown` 做物品冷却。

---

## 5. 复用本体实体做多段 / 连发

| 实体 | 用法 |
|---|---|
| `EntitySlashEffect` | 弧光；`AttackManager.doSlash(user, roll, offset, mute, critical, comboRatio)`、`SakuraEnd.doSlash(user, roll, colorCode, offset, critical, ?, damage, KnockBacks.toss)`（可带自定义伤害/击退） |
| `EntityDrive` | 幻影刃/波刃；`Drive.doSlash(user, roll, yRot, lifetime, colorCode, offset, critical, damage, knockback, speed)` —— **`yRot` 是弧度**；`roll=90` 竖波、`-90` 纵斩；`WaveEdge.doSlash(user, roll, lifetime, offset, critical, damage, minSpeed, maxSpeed, count)` 扇形多发 |
| `EntityJudgementCut` | `JudgementCut.doJudgementCut(user)` / `doJudgementCutJust(user)`（带 critical）/ `doJudgementCutSuper(user)` |
| `EntitySpiralSwords` | `new EntitySpiralSwords(RegistryEvents.SpiralSwords, level)` → `setOwner/setColor/setRoll(0)/setDamage` → `startRiding(user, true)` → `setDelay(360/count*i)` → `addFreshEntity`；调用 `doFire()` 沿轨道径向射出（穿透 5，200 tick 未放自动爆） |
| `EntityStormSwords` | 骑**目标**实体，20 tick 后自动朝目标齐射（需要锁定目标） |
| `EntityBlisteringSwords` / `EntityHeavyRainSwords` | 骑施术者/目标，参考 `SummonedSwordArts` 的调用参数 |
| `AttackManager.doSlash` | 起手弧光（`-80F` 纵斩、`-30F` 横斩等） |
| `StunManager::setStun` | 作为 `addHitEffect` 附带硬直 |
| `FallHandler::fallDecrease` | 空中状态减缓下落 |
| `AttackManager.isPowered(entity)` | 判断超限状态（可据此改伤害/分支） |

---

## 6. 自定义实体

### 6.1 继承 `EntityAbstractSummonedSword`（SlashExpansion `SenbonzakuraSwordEntity`、`WanJianGuiZongSwordEntity`）

- 自动获得飞行、命中、剑形渲染、颜色；构造里 `setPierce((byte)n)`、`setNoGravity(true)`；
- 额外参数用 `SynchedEntityData.defineId` + `EntityDataAccessor`（如 SPEED、TARGET_OFFSET）；
- 覆写 `onHitEntity`：先 `((ServerLevel)level()).sendParticles(...)` 再 `super.onHitEntity`；
- 用静态计数器（`onCreated/onRemovedFromWorld`）限制同屏数量；
- 1.21.1 需要自己注册 `EntityType`（`DeferredRegister<EntityType<?>>` + `EntityType.Builder`）和客户端 `EntityRenderersEvent.RegisterRenderers`。

### 6.2 继承本体实体做特化（28th Blade）

- `extends EntityJudgementCut` 覆写 `getPotionEffects()` 返回 `List.of()`（去掉默认毒）；
- `extends EntityDrive` 增加 `CarrierPayload`、`Set<UUID> resumedTargets`（防重复命中/支持续接）、额外 NBT/Codec 字段。

### 6.3 继承 `Projectile` 从零写（yakumo `MagicCircleEntity`、chaos `AuraRingEntity`、Negore `EntityCountableSwords`、primeval `AreaAttackEnity`）

- `MagicCircleEntity`：`setXRot(90)` 平铺、`rotationAngle/prevRotationAngle` 每 tick +10°、`getRenderRotation(partialTicks)` 最短路径插值、`doEffect()` 交子类、`LIFE_TIME` 走同步数据；
- `AreaAttackEnity`：`getAttackRange() = 5*tick/(tick+5)` 随时间扩大；`List<UUID> isAttack` 去重已命中；
- `EntityCountableSwords`：溢出伤害生成「连锁剑」（`isChainSword` 标记防无限递归）；**跳过同源目标时必须调用 `advancePierceForSkippedHit()` 推进穿透计数，否则单 tick 死循环**。

### 6.4 命中/目标判定

- 多部件实体（末影龙）射线检测：对 `PartEntity` 逐部件 `boundingBox.inflate(x).clip(start,end)`（Srelic `BlackHolePro`）；
- 目标筛选排序：`SpecialEffectSupport.radialTargets(level, player, center, radius)` 按距离排序（Finale）；
- `TargetSelector.getTargettableEntitiesWithinAABB` / `TargetSelector.lockon` / `RayTraceHelper.rayTrace`（本体工具）。

### 6.5 实体注册拦截 / 抹除（Arcsea `AnnihilationBlade`）

Mixin `ServerLevel.addEntity` HEAD + `CallbackInfoReturnable<Boolean>` `setReturnValue(false)`，配合 `forceRemove` 实现「彻底抹除」。

---

## 7. 自定义粒子

1. `record XxxParticleOptions(int color, float size, int life, …) implements ParticleOptions` + `MapCodec`/`StreamCodec`；
2. `DeferredRegister<ParticleType<?>>` 注册 `new ParticleType<>(false, XxxParticleOptions.DESERIALIZER)`；
3. 客户端 `TextureSheetParticle` 子类：
   - 构造里 `pickSprite(sprites)`、拆 RGB `setColor`、`setAlpha`、`quadSize`、`lifetime`、`gravity=0`、`friction`、`hasPhysics=false`；
   - 呼吸感：`quadSize = baseSize * (0.70 + 0.45*sin(t*π))`，`alpha = baseAlpha * (1-t)^1.5`；
   - 贴地法阵/光环：重写 `render(VertexConsumer, Camera, float)`，`poseStack` 绕 Y 自转 + 水平朝向（`Axis.YP/XZ`），快速张开后淡出；
4. `RegisterParticleProvidersEvent` 注册 `Provider(sprites)`；贴图放 `assets/<modid>/textures/particle/`；
5. 服务端 `ServerLevel.sendParticles(options, x,y,z, count, dx,dy,dz, speed)`。

---

## 8. 屏幕级反馈

- 服务端发自定义 payload（颜色、强度、持续 tick、震动幅度），客户端存入静态状态并 `ClientTickEvent` 倒计时；
- 镜头震动：`ViewportEvent.ComputeCameraAngles` 按剩余时间平方衰减给 yaw/pitch/roll 叠加 `sin(time*7.31)` 抖动（`ClientSfx`）；
- 闪光/暗角：`RenderGuiEvent` 用 `GuiGraphics` 画半透明全屏色块/径向渐变；
- 1.21.1 网络：`CustomPacketPayload` + `RegisterPayloadHandlersEvent` + `PayloadRegistrar`（替代 1.20.1 `SimpleChannel`）；
- 客户端代码用 `Dist.CLIENT` 隔离层（`FxClientBridge` 模式）避免专用服务端加载客户端类。

---

## 9. 后处理 / 残影 / 拖尾

- **PostChain**：`assets/<modid>/shaders/post/*.json` + `shaders/program/*.fsh/vsh`，在客户端 reload/tick 里挂到 `Minecraft.getInstance().gameRenderer`（Shizuku `TimeStopShaderManager`、KaBlade `LimpidityPostPipeline`）。兼容风险最高（光影/加速渲染），最后做。
- **残影**（Finale `AfterimageCapture`）：只在 CPU 上调玩家模型 `renderToBuffer` 收集顶点到 `float[]`（每面 12 个 float，最多 768 面），再用半透明 `RenderType` 画，不碰 GL 状态、不走盔甲/手持层。
- **拖尾**（silverstar `MeteorTrail`）：固定 `spacing` 的轨迹点列，`head` 跟实体、其余点超前一点就沿方向收回 `spacing`；`prev` 列表用于渲染插值；轨迹长度只取决于飞行距离、与帧率无关。

---

## 10. SE（SpecialEffect）写法

基类（本体 2.0.5 已确认）：

```java
public SpecialEffect(int requestLevel)                                // 需求等级
public SpecialEffect(int requestLevel, boolean isCopiable, boolean isRemovable)
public static boolean isEffective(SpecialEffect se, int level)        // requestLevel <= level
```
注册到 `SpecialEffect.REGISTRY_KEY`（`slashblade:special_effect`）自己的命名空间；刀 JSON 的 `"special_effects": ["<modid>:<id>"]` 引用。

| 套路 | 做法 | 代表 |
|---|---|---|
| 攻击给目标挂 debuff | `SlashBladeEvent.HitEvent` → `state.hasSpecialEffect(id)` → `target.addEffect(...)` | SlashExpansion `AbyssWhisper` |
| 命中概率触发范围伤害 | `HitEvent` + 随机 + `AABB` 内 `getEntitiesOfClass` + `hurt` | `DragonSoulResonance` |
| 等级门槛 + 自我增益 | `SlashBladeEvent.UpdateEvent`（`isSelected()`）+ `isEffective(se, player.experienceLevel)` + 短时长 `addEffect` | 丛雨丸 `MurasameBlessing`、Shizuku `Jingxin` |
| 改斩击本身（颜色/暴击/伤害） | `DoSlashEvent`：`state.setColorCode(...)`、`event.setCritical(true)`、`event.setDamage(...)` | `MurasameBlessing` |
| 永久解锁标记 | 击杀特定 Boss 时写刀 NBT（1.21.1 用 `DataComponents.CUSTOM_DATA`） | `DragonSoulResonance` |
| 冷却 | `Map<UUID, Long>` + `gameTime - last < cooldownTicks` | Finale `SpecialEffectSupport.tryStartCooldown` |
| 低血量/条件分支 | `getHealth()/getMaxHealth()`、经验等级 | `MurasameBlessing` |
| 概率 = 伤害量/100 | 触发幻影刃/追加效果 | Negore `AbsolutePower` |
| 群体治疗/清 debuff | `PlayerTickEvent` 每 N tick + `LivingHurtEvent` | Srelic `PathOfAbundance` |
| 溢出伤害连锁 | 命中后按溢出伤害生成新弹体（带防递归标记） | Negore `EntityCountableSwords` |
| 附魔跨槽位生效 | Mixin `EnchantmentHelper.getEnchantmentLevel` RETURN 叠加 | `MoreSlashBladeEnchantmentEffect` |
| SE 基类封装 | `SeEX` / `SpecialEffectEx`：`hasSpecialEffect(stack, id[, level])`、`hurtEventHandle(event, (player,target)->…)` | Srelic、Alchemy Kingdom |
| 合成继承规则 | 合成结果按「定义 SE 优先 / 普通 SE 合并取高 / 上限 4 个 / 超额丢定义侧」 | recasting2 `BladeSpecialEffectInheritanceHelper` |

可用本体事件钩子（2.0.5 `SlashBladeEvent` 内部类）：`DoSlashEvent`、`HitEvent`、`UpdateEvent`、`UpdateAttackEvent`、`PerformSlashArtEvent`、`ChargeActionEvent`、`NextComboEvent`、`NextOfTimeOutComboEvent`、`AddKillCountEvent`、`AddProudSoulEvent`、`PowerBladeEvent`、`SummonedSwordOnHitEntityEvent`、`BladeStandTickEvent`、`BladeStandAttackEvent`、`BreakEvent`；再加 NeoForge 的 `LivingHurtEvent`/`LivingDamageEvent.Pre/Post`/`LivingDeathEvent`/`PlayerTickEvent`。

其他 SE 细节：
- `SE` 的数值建议收进 config（`DaemonBladeConfig.CONFIG.xxx.get()`），服主可调；
- SE 文案：`slash_art.<ns>.<path>` 是 SA 名称；SE 的名称/描述键是 `se.<ns>.<path>` / `se.<ns>.<path>.desc`（与本体 `se.slashblade.wither_edge` 对照）。

---

## 11. Mixin 扩展点清单

| 目标 | 注入点 | 用途 | 代表 |
|---|---|---|---|
| `ComboState.Builder.build()` | HEAD | 发自定义事件让其它 mod 改连段 | mrqx 核心库 |
| `ComboState.tickAction` | `@WrapMethod` / `@Redirect Consumer.accept` | 施法上下文清理 / 每流派独立时间线 | 28th Blade、Blade-Tetra |
| `ComboCommands.initDefaultStandByCommands` | HEAD | 往 `DEFAULT_STANDBY` 注入新按键组合 | RoughBlade |
| `SlashEffectRenderer.render*` | HEAD cancellable | 按刀/SE 切换整套斩击渲染器 | yakumo、StellerDancy |
| `EntitySlashEffect.tick` | HEAD | 刀光路径 `clip` 地面生成落地粒子 | yamazakura |
| `EntityDrive.onHitEntity` | HEAD | 命中前执行法术联动 | SlashNouveau |
| `SummonedSwordArts.onInputChange` | `@At("INVOKE")` + `ci.cancel()` | 替换特定刀的召唤剑输入 | Srelic |
| `AttackManager.doSlash` / `SakuraEnd.doSlash` | HEAD 压栈 / RETURN 弹栈 | 捕获挥刀原始参数（不替换方法） | recasting2 |
| `EnchantmentHelper.getEnchantmentLevel` | RETURN | 扩展附魔跨槽位生效 | MoreSlashBladeEnchantmentEffect |
| `LivingEntity.setHealth` | HEAD cancellable | 血量下调保护/免伤窗口 | SlashExpansion |
| `ServerLevel.addEntity` | HEAD cancellable | 拒绝特定实体注册（彻底抹除） | AnnihilationBlade |

---

## 12. 数值设计经验（来自多个附属）

- 触发概率 = 伤害量 / 100（上限 100%）——把「伤害越高越容易触发」做成直觉公式；
- 数量/伤害随 rank、强化次数（refine）、附魔等级缩放：`count = min(16 + refine*2, 64)`；`damage = 目标最大生命/2 + 基础攻击 + (附魔+强化+rank) 系数`；
- 双色交替（`i % 2` 选颜色）让多段弹体有层次；
- 多段/连锁：`List<UUID> isAttack` 去重、`isChainSword` 防递归、上限 + 满则只刷新寿命；
- 剑光颜色统一取 `state.getColorCode()`（即刀的 `summon_sword_color`）；
- 冷却用 `player.getCooldowns().addCooldown(item, ticks)` 或 `Map<UUID, Long>`。

---

## 13. 许可证红线

- GPL-3.0（SlashExpansion、终焉藏刀阁、施魔更哥、重铸2 部分…）：只读思路，**不能**抄进 MIT 项目；
- LGPL-3.0（Shizuku-Blade、万物皆为刃）：同上；
- MPL-2.0（KaBlade）：文件级 copyleft；
- MIT（核心库、丛雨丸、模板、百构流派…）：可借但保留声明，建议按思路重写；
- 无 LICENSE（Skydeity、千界万锻、幻想塑愿、尼格洛兹…）：默认保留所有权利，只当「看到有这种玩法」。
