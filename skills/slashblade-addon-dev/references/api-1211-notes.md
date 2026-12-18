# 1.21.1 / NeoForge 拔刀剑附属 API 速查与踩坑

> 基于 **SlashBlade: Resharped 2.0.5-1.21.1** 发布 jar 的反编译源码核对（类名/方法签名以此为准），
> 以及本仓库实装「霜天万华」「千本舞」两个 SA 的经验。2.2.x 分支源码基本一致，个别新字段（如 `destructable`、`root_combo` 新写法）以 jar 为准。

---

## 1. 注册表与注册方式

| 注册表 | RegistryKey 字段 | 我们的写法（DeferredRegister） |
|---|---|---|
| `slashblade:slash_arts` | `SlashArts.REGISTRY_KEY` | `DeferredRegister.create(SlashArts.REGISTRY_KEY, MODID)` |
| `slashblade:combo_state` | `ComboState.REGISTRY_KEY` | `DeferredRegister.create(ComboState.REGISTRY_KEY, MODID)` |
| `slashblade:special_effect` | `SpecialEffect.REGISTRY_KEY` | `DeferredRegister.create(SpecialEffect.REGISTRY_KEY, MODID)` |
| `slashblade:named_blades` | `SlashBladeDefinition.REGISTRY_KEY`（**数据包注册表**，不是代码注册） | 放 `data/<ns>/slashblade/named_blades/*.json`，文件路径即注册 ID（`<ns>:<文件名>`） |
| 自定义实体 | `Registries.ENTITY_TYPE` | `DeferredRegister.create(Registries.ENTITY_TYPE, MODID)` + `EntityType.Builder` |
| 自定义粒子 | `Registries.PARTICLE_TYPE` | `DeferredRegister.create(Registries.PARTICLE_TYPE, MODID)` |

- 在 `@Mod` 构造函数注入 `(IEventBus modEventBus, ModContainer modContainer)`，调用各 `DeferredRegister.register(modEventBus)`。
- 本体自己的 `RegistryEvents` 里有 `SpiralSwords`、`StormSwords`、`BlisteringSwords`、`HeavyRainSwords`、`Drive`、`SlashEffect`、`JudgementCut` 等 `EntityType` 字段可直接用。
- 数据包注册表会扫描所有命名空间：`data/<任意ns>/slashblade/named_blades/*.json` 都会被加载，ID = `<ns>:<文件名>`。

---

## 2. 核心类速查

### 2.1 `SlashArts`（`mods.flammpfeil.slashblade.slasharts.SlashArts`）

```java
new SlashArts(Function<LivingEntity, ResourceLocation> comboState)
    .setComboStateJust(Function<LivingEntity, ResourceLocation>)   // Jackpot 时机分支
    .setComboStateSuper(Function<LivingEntity, ResourceLocation>)  // Super（超限）分支，默认指向 JUDGEMENT_CUT_END
    .setProudSoulCost(int)                                         // 默认 20
getComboState(user) / getComboStateJust(user) / getComboStateSuper() / getProudSoulCost()
doArts(ArtsType type, LivingEntity user)   // Jackpot→Just, Success→普通, Super→Super, Fail→NONE
getDescriptionId()                          // "slash_art.<ns>.<path>"
```
- 语言键：`slash_art.<ns>.<path>` 名称、`slash_art.<ns>.<path>.desc` 描述（JEI 用）。
- 释放流程（`ItemSlashBlade.releaseUsing`）：需要刀未断未封 **且 `SwordType.ENCHANTED`（附魔）**；`doChargeAction` 按蓄力 tick 判 `Fail/Jackpot/Success`；
  成功后扣 `getProudSoulCost()` 耀魂，不足则刀掉 1 耐久；创造模式不扣。
- `doChargeAction` 的切换条件：`!NONE && 当前状态 != 目标状态 && 目标存在 && 当前状态.priority > 目标状态.priority`。

### 2.2 `ComboState`（`mods.flammpfeil.slashblade.registry.combo.ComboState`）

```java
ComboState.Builder.newInstance()
    .startAndEnd(int startFrame, int endFrame)   // 引用 motionLoc 的帧号（默认 ExMotionLocation）
    .priority(int)          // 默认 1000；SA 用 50
    .speed(float)           // 默认 1.0；影响时长 = ms(|end-start| / speed)
    .motionLoc(ResourceLocation)   // 默认 DefaultResources.ExMotionLocation = slashblade:combostate/motion.vmd
    .next(Function<LivingEntity, ResourceLocation>)          // 点击/推进时求值
    .nextOfTimeout(Function<LivingEntity, ResourceLocation>) // 帧时长耗尽后跳转
    .addTickAction(Consumer<LivingEntity>)   // 每 tick（TimeLineTickAction 用 persistentData "slashblade.lastProcessedTick"）
    .addHoldAction(Consumer<LivingEntity>)   // 蓄力按住时
    .clickAction(Consumer<LivingEntity>)     // 进入状态瞬间（updateComboSeq 里调用）
    .addHitEffect(BiConsumer<LivingEntity, LivingEntity>)   // 命中目标/攻击者 → 常见 StunManager::setStun
    .releaseAction(BiFunction<LivingEntity, Integer, SlashArts.ArtsType>)  // 默认 Fail；收招用 ComboState::releaseActionQuickCharge
    .rotationKeyframe(int tick, float deg)   // 模型持刀旋转（逐 tick 最近关键帧）
    .timeout(int ms)                         // 额外超时
    .loop() / .aerial()
```
- `getTimeoutMS() = ms(|end-start| / speed) + timeout`（30 帧 = 1 秒，20 tick = 1 秒）。
- 常用帧段：`400..459`/`459..488`（横斩+收刀）、`1600..1659`（纵斩/波刃）、`2200..2277`（虚空斩）、`725..743`（円刃）、`1100..1122`（模板短招）。
- `ComboState.TimeoutNext.buildFromFrame(n, next)`：n tick 之前点击返回「当前 comboSeq」（留在本状态），之后点击返回 `next`。
- 状态结束（`nextOfTimeout → slashblade:none`）后，玩家再攻击会由 `progressCombo` 走 `comboRoot`（standby）的指令表重新起手，属正常。

### 2.3 `SpecialEffect`

```java
public SpecialEffect(int requestLevel)                                  // 需求等级
public SpecialEffect(int requestLevel, boolean isCopiable, boolean isRemovable)
public static boolean isEffective(SpecialEffect se, int level)
public static boolean isEffective(ResourceLocation id, int level)
```
- 判刀是否带 SE：`state.hasSpecialEffect(seId)`（`ISlashBladeState`），或自己封装 `hasSpecialEffect(stack, id)`（`BladeStateAccess.of(stack)`）。
- 名称/描述键：`special_effect.<ns>.<path>` 与 `special_effect.<ns>.<path>.desc`（以本体 `assets/slashblade/lang/zh_cn.json` 为准）。

### 2.4 事件（`mods.flammpfeil.slashblade.event.SlashBladeEvent` 内部类）

`DoSlashEvent`（可取消，可改 roll/critical/damage/knockback；`getSlashBladeState().setColorCode` 改色）、`HitEvent`（可取消，user/target/blade/state）、`UpdateEvent`（刀在背包每 tick，`isSelected()` 是否主手）、`UpdateAttackEvent`、`PerformSlashArtEvent`（可 `setComboState` 改目标状态，`getType()`、`getSlashArtsKey()`）、`ChargeActionEvent`、`NextComboEvent`、`NextOfTimeOutComboEvent`、`AddKillCountEvent`、`AddProudSoulEvent`、`PowerBladeEvent`、`SummonedSwordOnHitEntityEvent`、`BladeStandTickEvent`、`BladeStandAttackEvent`、`BreakEvent`。

### 2.5 攻击/实体辅助

- `AttackManager`：`doSlash(user, roll, centerOffset, mute, critical, comboRatio)`、`doSlash(user, roll, colorCode, centerOffset, mute, critical, comboRatio, knockback)`、`areaAttack(...)`、`doManagedAttack(consumer, target, forceHit, resetHit)`、`doVoidSlashAttack`、`playQuickSheathSoundAction`、`playPiercingSoundAction`、`getSlashBladeDamageScale`、`isPowered`。
- `Drive.doSlash(user, roll, yRot, lifetime, colorCode, centerOffset, critical, damage, knockback, speed)` —— **`yRot` 为弧度**（进 `Vec3.yRot`）。
- `WaveEdge.doSlash(user, roll, lifetime, colorOffset…, minSpeed, maxSpeed, count)`。
- `SakuraEnd.doSlash(user, roll, colorCode, centerOffset, critical, ?, damage, knockback)`。
- `CircleSlash.doCircleSlashAttack(user, yRotDeg)`。
- `JudgementCut.doJudgementCut / doJudgementCutJust / doJudgementCutSuper(user)`。
- `SummonedSwordArts.getInstance().findTarget(ServerPlayer, lockedTarget)` 可复用找目标逻辑。
- `StunManager.setStun`、`FallHandler.fallDecrease`、`UserPoseOverrider.setRot(entity, deg, true)` / `resetRot`。
- `KnockBacks.cancel / toss / smash …`。

### 2.6 刀状态（`BladeStateAccess.of(stack)` → `Optional<ISlashBladeState>`）

`getTranslationKey()`（即刀名键）、`getColorCode()`、`getSlashArtsKey()`、`getSlashArts()`、`getProudSoulCount()`/`setProudSoulCount`、`getKillCount()`/`setKillCount`、`getRefine()`/`setRefine`、`getBaseAttackModifier()`、`getComboSeq()`、`getComboRoot()`、`getElapsedTime(living)`、`getTargetEntity(level)`、`isBroken()`、`isSealed()`、`hasSpecialEffect(rl)`、`getLastActionTime()`、`setLastActionTime`、`setComboSeq`、`updateComboSeq(living, rl)`。
（内部实现类是包私有的 `ComponentBackedState`，外部用接口方法；反射/模拟时也要按接口类取方法。）

### 2.7 物品

`slashblade:slashblade`、`slashblade:slashblade_wood/bamboo/silverbamboo/white`、`slashblade:proudsoul`、`proudsoul_tiny`、`proudsoul_ingot`、`proudsoul_sphere`、`proudsoul_crystal`、`proudsoul_trapezohedron`。

---

## 3. 数据格式（1.21.1）

### 3.1 刀定义 `data/<ns>/slashblade/named_blades/<id>.json`

```jsonc
{
  "name": "<ns>:<id>",                       // 必填，与注册 ID 一致
  "properties": {
    "attack_base": 8.5,                      // float
    "max_damage": 70,                        // int
    "slash_art": "slashblade:wave_edge",     // 或 "<ns>:<自创SA>"
    "sword_type": ["bewitched"],             // 可选：none/edgefragment/broken/enchanted/bewitched/fierceredge/noscabbard/sealed/unbreakable/souleeater
    "special_effects": ["slashblade:wither_edge"], // 可选
    "root_combo": "slashblade:standby",      // 可选
    "unbreakable": false, "destructable": false  // 可选（destructable 为 2.2.x 字段，2.0.5 未识别，勿用于 2.0.5）
  },
  "render": {
    "model": "<ns>:model/named/xxx.obj",     // assets/<ns>/model/... （注意是 model 不是 models）
    "texture": "<ns>:model/named/xxx.png",
    "summon_sword_color": 7330303,           // 可选，RGB 整数
    "color_inverse": false,                  // 可选
    "carry_type": "katana",                  // 可选：none/default/pso2/ninja/katana/rninja
    "first_person_offset": [0, 0, 0]         // 可选
  },
  "enchantments": [{ "id": "minecraft:sharpness", "lvl": 3 }]  // 可选
}
```

### 3.2 合成表 `data/<ns>/recipe/<id>.json`

```jsonc
{
  "type": "slashblade:shaped_blade",
  "blade": "<ns>:<id>",                      // 产出的刀定义 ID
  "category": "equipment",
  "key": {
    "B": { "type": "slashblade:blade", "items": ["slashblade:slashblade"],
           "request": { "name": "<ns>:<前置刀>", "kill": 100, "proud_soul": 0, "refine": 0 } },  // request 可空 {} 表示任意无名刀
    "S": { "item": "slashblade:proudsoul_ingot" }   // 普通物品
  },
  "pattern": [" S ", "SBS", " S "],
  "result": { "id": "slashblade:slashblade", "count": 1 }
}
```
`request` 字段：`name`（必须与刀定义 ID 一致）、`kill`、`proud_soul`、`refine`、`enchantments`、`sword_type`。

### 3.3 语言键

- 刀名：`item.<ns>.<id>`（`Util.makeDescriptionId("item", rl)` = `item.<ns>.<path>`）
- SA 名：`slash_art.<ns>.<id>`；SA 描述：`slash_art.<ns>.<id>.desc`
- SE 名/描述：`special_effect.<ns>.<id>` / `.desc`
- 模组名/依赖：`META-INF/neoforge.mods.toml`（`modLoader="javafml"`、`loaderVersion="[1,)"`、`[[dependencies.<modid>]]` 至少 `neoforge`、`minecraft`、`slashblade` 三项 required，`ordering="AFTER"` 对 slashblade 更稳妥）

---

## 4. 踩过的坑（务必先看）

1. **`Drive.doSlash` 的 `yRot` 是弧度**（`Vec3.yRot` 在 1.21.1 用弧度）。传 `±18` 会变成 `±48°`；想要 ±20° 传 `±0.35F`。
2. **`LivingEntity` 没有 `playNotifySound`**（那是 `ServerPlayer` 的）；通用写法：`user.level().playSound(null, x, y, z, sound, source, vol, pitch)`。
3. **SA 状态 priority 必须 < 1000**（`none/standby` 默认 1000），否则 `doChargeAction` 不切换；惯例 50。
4. **`SA` 需要刀有附魔（`SwordType.ENCHANTED`）** 且未断未封，长按右键蓄力后松开才释放；`Fail`（蓄力不足）时 `doArts` 返回 `NONE`。
5. **`TimeLineTickAction` 的 tick 计数**依赖 `state.getElapsedTime(living) = gameTime - lastActionTime`，进入状态时 `updateComboSeq` 会清 persistentData 的 `slashblade.lastProcessedTick`。
6. **`TimeLineTickAction` 在 `getComboSeq()==NONE` 时直接 return**——`nextOfTimeout → none` 之后不会再触发。
7. **`ItemStack` 改 NBT 用 `DataComponents.CUSTOM_DATA`**（`getOrDefault(..., CustomData.EMPTY)` / `set(...)`），不要用 `getOrCreateTag()`（1.21.1 不存在）。
8. **`Projectile.setOwner` 在 1.21.1 是 public**（`ss.setOwner(user)` 可编译）；`EntityAbstractSummonedSword` 还有 `setShooter`。
9. **`Vec3`/`AABB`/`Mth`**：`AABB.inflate(r)` 做范围；`Mth.sqrt` 在 1.21.1 仍在（已弃用，建议 `Math.sqrt`）；`Mth.randomBetween`、`Mth.clamp` 可用。
10. **`DataComponents`/`HolderLookup.Provider`**：读取注册表用 `server.registryAccess()`（`HolderLookup.Provider`）。
11. **`Registry.get(...)`**：1.21.1 仍有 `get(ResourceKey)` / `get(ResourceLocation)`，也有 `getOptional(...)`；`get(ResourceLocation)` 在 1.21.2+ 才移除（改名 `getValue`）——写附属时用 `getOptional` 或 `ResourceKey` 版本更面向未来。
12. **`getTranslationKey()` 才是刀的翻译键**（不是 `getDescriptionId`），判定"哪把刀"用 `state.getTranslationKey()` 或 `state.getSlashArtsKey()`。
13. **服务端/客户端分离**：`SlashArts`/`ComboState`/`SpecialEffect` 在两端都要注册（代码注册自动双端）；自定义实体客户端渲染用 `EntityRenderersEvent.RegisterRenderers`；`Dist.CLIENT` 代码别在 common 里直接引用。
14. **`ItemStack.isSameItemSameComponents`**（1.21.1 已无 `isSameItemSameTags`）。

---

## 5. 1.20.1 Forge → 1.21.1 NeoForge 移植对照

| 1.20.1 Forge | 1.21.1 NeoForge |
|---|---|
| `net.minecraftforge.registries.DeferredRegister` / `RegistryObject` | `net.neoforged.neoforge.registries.DeferredRegister` / `DeferredHolder` |
| `@Mod.EventBusSubscriber` | `@EventBusSubscriber(modid = …)` |
| `blade.getCapability(ItemSlashBlade.BLADESTATE)` | `BladeStateAccess.of(stack)`（返回 `Optional<ISlashBladeState>`） |
| `blade.getOrCreateTag()` | `DataComponents.CUSTOM_DATA` + `CustomData` |
| `SimpleChannel` | `CustomPacketPayload` + `RegisterPayloadHandlersEvent` + `PayloadRegistrar` |
| `PlayMessages.SpawnEntity` / `createInstance` | `EntityType` 注册 + `EntityRenderersEvent.RegisterRenderers`（复杂生成数据用 `IEntityWithComplexSpawn`） |
| `TickEvent.PlayerTickEvent` | `PlayerTickEvent`（`net.neoforged.neoforge.event.tick.PlayerTickEvent`，Pre/Post 分开） |
| `Capability` 附件 | `AttachmentType` + `entity.getData/setData` |
| `ViewportEvent.ComputeCameraAngles` / `RenderGuiEvent` | 同名，包 `net.neoforged.neoforge.client.event.*` |
| `@Mod` 构造 `FMLJavaModLoadingContext.get().getModEventBus()` | 构造函数参数注入 `IEventBus modEventBus, ModContainer modContainer` |

---

## 6. 构建与验证工作流（ModDevGradle 1.0.17 + NeoForge 21.1.228）

```bash
# 首次构建（下载 NeoForge/MC/映射，约 400MB 缓存）
./gradlew build
# 若命令行代理访问不了 maven.neoforged.net 但系统代理可以（Windows 常见 127.0.0.1:7897）：
unset HTTP_PROXY HTTPS_PROXY; gradle build -Dhttp.proxyHost=127.0.0.1 -Dhttp.proxyPort=7897 \
  -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=7897 -Dhttp.nonProxyHosts="localhost|127.0.0.1"
# 编译依赖本体 API（MMMaven，settings.gradle 里声明仓库）：
#   compileOnly "mods.flammpfeil.slashblade:SlashBlade_Resharped:2.0.5-1.21.1"
```

- `build.gradle` 关键点：`plugins { id 'net.neoforged.moddev' version '1.0.17' }`、`neoForge { version = '21.1.228'; runs { client{} server{} data{} }; mods { "<modid>" { sourceSet(sourceSets.main) } } }`、Java 21 toolchain。
- 服务端实测：把 `SlashBlade_Resharped-2.0.5-1.21.1.jar` 放 `run/mods/`，`run/eula.txt` 写 `eula=true`，`gradle runServer`。
  日志里应出现 `Slash Blade:Resharpened 2.0.5-1.21.1 (slashblade)` 与 `霜月拔刀剑 ... (<modid>)`。
- 运行时探针（临时文件，验证完删除）：`@EventBusSubscriber(modid=…)` 监听 `ServerStartedEvent`，用反射/直接调用检查：
  - `server.registryAccess().registry(ResourceKey.createRegistryKey(RL("slashblade","named_blades")))` 里我们的条目与 `getBlade(access)`；
  - `slash_arts` / `combo_state` 注册表里我们的条目（`getComboState(null)`、`getComboStateJust(null)`、`getProudSoulCost`、`getTimeoutMS` 等）；
  - **时间线模拟**：`EntityType.ZOMBIE.create(level)` → `setItemSlot(MAINHAND, blade)` → `state.setComboSeq(rl)` → 循环 `state.setLastActionTime(gameTime - t)` + `combo.tickAction(zombie)`（t=1..36），统计生成的 `EntityDrive/EntitySlashEffect/EntitySpiralSwords/EntityJudgementCut` 数量与参数。
- 静态校验：写 `tools/validate_addon.py` 检查 JSON 字段、枚举、引用（刀 ID/前置刀/物品）、lang 键、OBJ 索引/UV、PNG 可读、jar 内容；每次改数据后跑一遍。
- 客户端渲染/手感必须进游戏看（`gradle runClient`）；服务端只能验证注册、数据解析与招式逻辑。

### 程序化占位美术（可选）

- OBJ：`v/vt/vn/f`（三角面），顶点单位与本体示例一致（刀沿 −X，刃长 ~300 单位，`v` 从 0.5~1.0 对应贴图上半部、0.25~0.5 手柄、0~0.25 护手），
  本体加载器 `WavefrontObject` 读取 `vt` 时会 `1 - v` 翻转；贴图 256×512 RGBA；UV 区间对应：刃 `v∈[0.5,1.0]`、柄 `v∈[0.25,0.5]`、护手 `v∈[0,0.25]`。
- 参考实现：本仓库 `tools/gen_art.py`（OBJ+贴图生成）、`tools/preview_model.py`（软件预览）。
