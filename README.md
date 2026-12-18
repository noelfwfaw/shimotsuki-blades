# 霜月拔刀剑 (Shimotsuki Blades)

《拔刀剑：重锋》(SlashBlade: Resharped) 的附属模组，添加「霜月」系列 5 把刀。

- 目标环境：Minecraft **1.21.1** / NeoForge **21.1.228** / SlashBlade: Resharped **2.0.0+**
- modId：`shimotsuki`
- 实现方式：**刀为数据驱动，SA 为 Java 注册**。每把刀由 `data/shimotsuki/slashblade/named_blades/*.json` 定义，
  由重锋的 `slashblade:named_blades` 数据包注册表加载；自创 SA 及其连招状态在 Java 中注册进重锋的
  `slashblade:slash_arts` / `slashblade:combo_state` 注册表。模型、贴图、语言文件、合成表、类文件全部打进同一个 mod jar。

## 刀具一览

| 刀 | ID | 攻击 | 耐久 | 特殊技 (SA) | 额外属性 | 合成核心材料 | 前置刀条件 |
|---|---|---|---|---|---|---|---|
| 霜月「初霜」 | `shimotsuki:hatsushimo` | 4.0 | 60 | 桜花斩 `sakura_end` | — | 铁锭 ×4 + 木刀 | — |
| 霜月「寒椿」 | `shimotsuki:sazanka` | 6.5 | 65 | 円斩 `circle_slash` | — | 耀魂锭 ×4 | 初霜，击杀 ≥ 50 |
| 霜月「冰轮」 | `shimotsuki:hyourin` | 8.5 | 70 | **霜天万华** `shimotsuki:hyourin_requiem`（自创，消耗 200 耀魂） | — | 耀魂结晶 ×4 | 寒椿，击杀 ≥ 100 |
| 霜月「朔风」 | `shimotsuki:sakufuu` | 10.0 | 75 | **千本舞** `shimotsuki:shimotsuki_mai`（自创，消耗 180 耀魂，含 Just 强化） | 妖 (bewitched) | 耀魂宝珠 ×4 | 冰轮，击杀 ≥ 150 |
| 霜月「天霜」 | `shimotsuki:tensou` | 12.5 | 80 | 虚空斩 `void_slash` | 特殊效果 `wither_edge`、**自创 SE 绝对零度** `shimotsuki:absolute_zero`、锋利 III | 下界合金锭 ×4 + 耀魂八面体 ×4 | 朔风，击杀 ≥ 200 |

- 「初霜」～「朔风」使用 `katana.obj`，「天霜」使用更长更宽的 `tachi.obj`。
- 刀名翻译键为 `item.shimotsuki.<id>`（`assets/shimotsuki/lang/zh_cn.json`、`en_us.json`）。
- 合成表类型为 `slashblade:shaped_blade`，`blade` 字段指向刀定义的注册 ID，可在 JEI 中查看。

## 目录结构

```
shimotsuki-blades/
├─ build.gradle / settings.gradle / gradle.properties   ModDevGradle 1.0.17 工程
├─ tools/{gen_art.py,validate.py,preview_model.py}      美术生成 / 静态校验 / 模型预览
├─ run/mods/SlashBlade_Resharped-2.0.5-1.21.1.jar       服务端测试用的本体 jar
└─ src/main/
   ├─ java/com/shimotsuki/blades/
   │  ├─ ShimotsukiBlades.java                         @Mod 入口，注册两个 DeferredRegister
   │  └─ registry/
   │     ├─ ShimotsukiSlashArts.java                   自创 SA 注册（hyourin_requiem 200 / shimotsuki_mai 180+Just）
   │     ├─ ShimotsukiSpecialEffects.java              自创 SE 注册（absolute_zero）
   │     ├─ ShimotsukiComboStates.java                 招式连招状态与时间线（3 个状态：hyourin_requiem / shimotsuki_mai / shimotsuki_mai_just）
   │     ├─ FrostDomain.java                           冰轮·霜域：ServerTickEvent 驱动的持续领域（80 tick，半径 6 格）
   │     └─ ../specialeffects/AbsoluteZero.java        天霜 SE「绝对零度」事件逻辑
   └─ resources/
      ├─ META-INF/neoforge.mods.toml                   模组声明，依赖 neoforge / minecraft / slashblade
      ├─ pack.mcmeta
      ├─ data/shimotsuki/slashblade/named_blades/*.json   刀定义
      ├─ data/shimotsuki/recipe/*.json                    合成表
      └─ assets/shimotsuki/
         ├─ lang/{zh_cn,en_us}.json
         └─ model/named/shimotsuki/{katana.obj,tachi.obj,<id>.png}
```

## 自创 SA

### 霜天万华 (`shimotsuki:hyourin_requiem`)

重锋里一个 SA 由两部分组成，我们都注册在自己的命名空间下：

1. `SlashArts`（注册表 `slashblade:slash_arts`）：只负责「按哪个键/什么类型 → 进入哪个连招状态」，并带耀魂消耗。
   ```java
   new SlashArts(entity -> ShimotsukiComboStates.HYOURIN_REQUIEM.getId()).setProudSoulCost(200)
   ```
2. `ComboState`（注册表 `slashblade:combo_state`）：真正的招式逻辑，用 `ComboState.Builder` + `TimeLineTickAction`
   按 tick 编排。霜天万华复用本体 `combostate/motion.vmd` 的 1600–1659 帧（约 39 tick / 1966 ms），priority 50：

   | tick | 动作 | 调用 |
   |---|---|---|
   | 2 | 起手斩击弧光 | `AttackManager.doSlash(user, -80F, ZERO, false, false, 0.21F)` |
   | 3 | 扇形三连霜刃（约 ±20°） | `Drive.doSlash(user, 90F, yRot, 20, color, ZERO, false, 0.5, KnockBacks.cancel, 1.1F)` ×3 |
   | 8–11 | 回旋四连斩 | `CircleSlash.doCircleSlashAttack(user, 180/90/0/-90)` |
   | 14 | 收招弧光 | `AttackManager.doSlash(...)` |
   | 15 | 纵斩终结 | `Drive.doSlash(user, -90F, 0F, 10, color, ZERO, false, 1.5, KnockBacks.cancel, 2.0F)` |
   | 16 | 原地开启**霜域** | `FrostDomain.open(user)`（见下方「霜域」） |
   | 30 | 收刀音效 | `AttackManager.playQuickSheathSoundAction` |

   - tick 8–13 带 `rotationKeyframe`（72°→360°→0°）做回旋的模型转身；命中附带 `StunManager::setStun` 硬直。
   - 剑光颜色取刀自身的 `summon_sword_color`（冰轮为青色 `0x6FD9FF`）。
   - 点击取消：`next = TimeoutNext.buildFromFrame(30, → none)`（30 tick 后点击可提前收招），超时 `nextOfTimeout → none`。
   - 注意：`Drive.doSlash` 的 `yRot` 参数直接进 `Vec3.yRot()`，**1.21.1 里是弧度**，所以写的是 ±0.35 而不是 ±20。

3. 语言键：`slash_art.shimotsuki.hyourin_requiem`（名称）与 `slash_art.shimotsuki.hyourin_requiem.desc`（JEI 描述）。
4. 刀定义里把 `"slash_art"` 写成 `"shimotsuki:hyourin_requiem"` 即可；SA 宝珠（`proudsoul_sphere`）会自动出现在本体
   创造标签页的 SA 列表里（本体遍历整个 SA 注册表生成）。

调参入口都在 `ShimotsukiComboStates#buildHyourinRequiem`：改 tick 数字调整节奏，改 `0.5D/1.5D` 改伤害倍率，
改 `startAndEnd` 改动作时长，改 `setProudSoulCost(200)` 改耀魂消耗。

### 千本舞 (`shimotsuki:shimotsuki_mai`)

挂在「朔风」上的奥义：召来环绕自身的霜刃，齐射而出，再以精准次元斩收尾；在 Just 时机释放会升级成两轮剑雨。

- `SlashArts`：`cost = 180`，`comboState = shimotsuki:shimotsuki_mai`，
  `setComboStateJust(...) = shimotsuki:shimotsuki_mai_just`（Just 时机由本体 `doChargeAction` 的 `Jackpot` 分支选中）。
- 环绕剑直接用本体的 `EntitySpiralSwords`：`new EntitySpiralSwords(RegistryEvents.SpiralSwords, level)` →
  `setOwner/setColor/setRoll(0)/setDamage` → `startRiding(user, true)` → `setDelay(360 / count * i)` → `addFreshEntity`。
  它们会绕着施术者以 2 格半径公转；调用 `doFire()` 后立即脱离并沿当前轨道方向以 3.0 速度射出（穿透 5）。
- 终结的「精准次元斩」= `JudgementCut.doJudgementCutJust(user)`（本体里会标记 `isCritical` 的那一版）。

| tick | 普通版 `shimotsuki_mai` | Just 强化版 `shimotsuki_mai_just` |
|---|---|---|
| 2 | 起手弧光 + 召唤 **6** 把环绕剑（伤害 1.0，间隔 60°） | 起手弧光 + 召唤 **8** 把环绕剑（伤害 1.6，间隔 45°） |
| 10 | — | 第一轮齐射（8 把） |
| 12 | 齐射（6 把同时射出） | 再召唤 **6** 把环绕剑（伤害 1.6，间隔 60°） |
| 18 | 精准次元斩 | — |
| 20 | — | 第二轮齐射（6 把） |
| 24 | — | 精准次元斩 |
| 28 / 30 | 收刀音效 | 收刀音效（tick 30） |

- tick 2–6 有 `rotationKeyframe`（90°→360°→0°）做召唤时的旋身；命中附带硬直；动作同样复用 1600–1659 帧 / 1966 ms。
- 语言键：`slash_art.shimotsuki.shimotsuki_mai`、`slash_art.shimotsuki.shimotsuki_mai.desc`；「朔风」刀定义 `slash_art` 已指向它。
- 调参入口：`ShimotsukiComboStates#buildShimotsukiMai(boolean just)`——剑数、伤害（`summonSpiralSwords` 第三参，实际伤害 =
  `ceil(damage)` × 刀伤害缩放）、齐射/次元斩的 tick、`setProudSoulCost(180)`。

### 霜域（`FrostDomain`，霜天万华的收招余韵）

霜天万华在 tick 16 调用 `FrostDomain.open(user)`，在施术者原地留下一个 80 tick、半径 6 格的冰霜领域；
状态全部放在静态列表里，由 `ServerTickEvent.Post` 驱动（不新建实体）：

| 周期 | 效果 |
|---|---|
| 每 4 tick | 把领域内敌对生物往中心拉（距离 < 0.6 格不拉，`setDeltaMovement` 加 0.06 向心 + 0.02 上抬，`hurtMarked = true`） |
| 每 20 tick | 刷新缓慢 II（45 tick） |
| 每 20 tick（20/40/60） | 伤害一次：`1 + 刀基础攻击 × 0.35`（冰轮 ≈ 3.98），先把 `invulnerableTime` 清零再 `hurt` |
| 每 2 tick / 10 tick | 领域边缘一圈雪片 / 中心一团雪雾（`ParticleTypes.SNOWFLAKE`） |
| tick 80 | 终爆：1.5 倍伤害 + 80 颗雪片 + `GLASS_BREAK` 音效，随后移除 |

- 同一施术者同时只保留一个霜域（再次施放替换旧的）；`ServerStoppingEvent` 清空；伤害源优先用 `playerAttack(施术者)`，否则 `magic()`。
- 调参入口都在 `FrostDomain` 顶部常量：`DURATION_TICKS`、`RADIUS`、`PULL_STRENGTH`、`SLOW_AMPLIFIER`、`DAMAGE_PER_ATTACK`、`BURST_MULTIPLIER`。

## 自创 SE：绝对零度 (`shimotsuki:absolute_zero`)

挂在「天霜」上的 SE（`SpecialEffect(30, false, true)`：需求 30 级、不可复制、可移除），实现在 `specialeffects/AbsoluteZero.java`：

| 钩子 | 效果（经验 ≥ 30 时生效） |
|---|---|
| `SlashBladeEvent.HitEvent` | 目标获得缓慢 II（80 tick）+ 虚弱 I（60 tick），`ticksFrozen += 100`（上限 300），目标处 12 颗雪片粒子 |
| `SlashBladeEvent.DoSlashEvent` | 斩击伤害 ×1.15，25% 概率 `setCritical(true)` |
| `SlashBladeEvent.UpdateEvent` | 主手选中时维持抗性提升 I（60 tick 刷新，不显示图标） |

- 语言键：`se.shimotsuki.absolute_zero`、`se.shimotsuki.absolute_zero.desc`；刀 JSON 的 `"special_effects": ["slashblade:wither_edge", "shimotsuki:absolute_zero"]`。
- 非玩家实体（生物/服务端模拟）视为满级，方便在僵尸身上跑通逻辑；玩家按 `player.experienceLevel` 判定。
- 调参入口：`AbsoluteZero` 顶部常量（`REQUIRED_LEVEL`、`CRIT_CHANCE`、`SLASH_DAMAGE_MULTIPLIER`）与各事件里的时长/等级。


## 安装

把 `dist/shimotsuki-blades-1.0.0.jar` 放进 `mods/` 文件夹，与 SlashBlade: Resharped（1.21.1 版）一起启动即可。
进游戏后用 JEI 搜「霜月」查看合成路线，或 `/give` 获取刀（`slashblade:slashblade` + 对应刀定义由合成表生成）。

## 构建

### 方式一：标准 ModDevGradle 构建（需要能访问 maven.neoforged.net）

```bash
./gradlew build          # 或 gradle build
# 产物：build/libs/shimotsuki-blades-1.0.0.jar
./gradlew runClient      # 本地开客户端测试
./gradlew runServer      # 本地开服务端测试（可看数据包加载日志）
```

首次构建会下载 NeoForge 21.1.228、Minecraft 1.21.1、映射表等（约 400 MB 缓存，首次约 4 分钟），之后增量构建只需几秒。

如果命令行环境的代理访问不了 `maven.neoforged.net`、但浏览器能打开该仓库，可显式指定系统代理（Windows 上 `127.0.0.1:7897` 是常见本地代理端口，以实际为准）：

```bash
gradle build -Dhttp.proxyHost=127.0.0.1 -Dhttp.proxyPort=7897 \
             -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=7897 \
             -Dhttp.nonProxyHosts="localhost|127.0.0.1"
```

做服务端验证时，把重锋本体 jar 放进 `run/mods/`（本仓库测试用的是 `SlashBlade_Resharped-2.0.5-1.21.1.jar`），然后 `gradle runServer`。

### 方式二：静态校验

```bash
python tools/validate.py         # 校验：JSON 字段、枚举值、资源引用、语言键、OBJ/PNG、jar 内容
```

自创 SA 的 Java 代码编译依赖重锋本体（`compileOnly "mods.flammpfeil.slashblade:SlashBlade_Resharped:2.0.5-1.21.1"`，
来自 `settings.gradle` 里声明的 MMMaven 仓库 `https://raw.github.com/0999312/MMMaven/main/repository`），
因此必须走方式一的 Gradle 构建，不再支持离线打包。

## 再加一把刀

1. 复制 `data/shimotsuki/slashblade/named_blades/hatsushimo.json` 改名为新 ID，修改
   `name`（必须与文件名一致：`shimotsuki:<文件名>`）、`properties`、`render.texture`。
2. 在 `assets/shimotsuki/model/named/shimotsuki/` 放入贴图（256×512 RGBA，或任意 16 的倍数尺寸），
   模型可复用 `katana.obj` / `tachi.obj`，也可以放自己的 `.obj`。
3. 在 `assets/shimotsuki/lang/zh_cn.json`、`en_us.json` 添加 `item.shimotsuki.<id>`。
4. 复制 `data/shimotsuki/recipe/hatsushimo.json` 改 `blade`、`pattern`、`key` 写合成表。
5. 跑一遍 `tools/validate.py`，再打包。

刀定义可用字段（对照 1.21.1 分支的 Codec）：

```jsonc
{
  "name": "shimotsuki:example",            // 必填，ResourceLocation
  "properties": {
    "attack_base": 4.0,                    // 基础攻击
    "max_damage": 60,                      // 耐久
    "slash_art": "slashblade:sakura_end",  // 见下方 SA 列表
    "sword_type": ["bewitched"],           // 可选：none/edgefragment/broken/enchanted/bewitched/fierceredge/noscabbard/sealed/unbreakable/souleeater
    "special_effects": ["slashblade:wither_edge"], // 可选
    "root_combo": "slashblade:standby",    // 可选
    "unbreakable": false, "destructable": false // 可选
  },
  "render": {
    "model": "shimotsuki:model/named/shimotsuki/katana.obj",
    "texture": "shimotsuki:model/named/shimotsuki/example.png",
    "summon_sword_color": 16767354,        // 可选，剑光/幻影剑颜色（RGB 整数）
    "carry_type": "katana"                 // 可选：none/default/pso2/ninja/katana/rninja
  },
  "enchantments": [{ "id": "minecraft:sharpness", "lvl": 3 }]  // 可选
}
```

可用 `slash_art`：`slashblade:none`、`judgement_cut`、`sakura_end`、`void_slash`、`circle_slash`、
`drive_vertical`、`drive_horizontal`、`wave_edge`、`piercing`（均带 `slashblade:` 前缀），
以及本附属自创的 `shimotsuki:hyourin_requiem`（霜天万华）、`shimotsuki:shimotsuki_mai`（千本舞）。

## 美术与版权说明

- 当前模型（`katana.obj`、`tachi.obj`）与 5 张贴图均由 `tools/gen_art.py` 程序化生成，属于**占位级**美术资源，
  可自由替换为手工模型/贴图。
- SlashBlade: Resharped 代码为 MIT，但 `gradle.properties` 标注 **Art Resources: All Rights Reserved**，
  因此本附属**没有**复用本体的任何模型或贴图文件。

## 已验证 / 未验证

- 标准构建：`gradle build`（ModDevGradle 1.0.17 + NeoForge 21.1.228）成功，产物即 `build/libs/shimotsuki-blades-1.0.0.jar`，
  `dist/shimotsuki-blades-1.0.0.jar` 是同一份文件。
- 专用服务端实测（NeoForge 21.1.228 + SlashBlade: Resharped 2.0.5-1.21.1，日志无解析错误）：
  - `slashblade:named_blades` 注册表共 31 条（本体 26 + 本附属 5），5 把刀全部命中；
  - 每把刀 `getBlade()` 生成物品成功，物品为 `slashblade:slashblade`，耐久分别为 60/65/70/75/80，`tensou` 多一个附魔组件；
  - 5 个 `slashblade:shaped_blade` 配方全部加载（全服共 1331 个配方），`getResultItem` 已能解析出对应刀名。
- 自创 SA 实测（同一专用服务端，临时探针已移除）：
  - `slashblade:slash_arts` 共 10 条（本体 9 + `shimotsuki:hyourin_requiem`），消耗 200、指向连招状态 `shimotsuki:hyourin_requiem`、
    名称键 `slash_art.shimotsuki.hyourin_requiem`；
  - `slashblade:combo_state` 共 93 条（本体 92 + `shimotsuki:hyourin_requiem`），priority 50、帧 1600–1659、speed 1.0、
    超时 1966 ms、动作 `slashblade:combostate/motion.vmd`；
  - `shimotsuki:hyourin` 刀定义解析出的 SA 为 `shimotsuki:hyourin_requiem`、消耗 200；
  - 在僵尸身上模拟整套时间线（1→36 tick）：生成 4 个 `EntityDrive`（3 个扇形 +20°/0°/-20° + 1 个终结纵斩）与
    6 个 `EntitySlashEffect`（起手 1 + 回旋 4 + 收招 1），数量、角度与设计一致，无异常。
  - 千本舞：`slashblade:slash_arts` 共 11 条（新增 `shimotsuki:shimotsuki_mai`，消耗 180，`state=shimotsuki_mai`、
    `justState=shimotsuki_mai_just`）；`slashblade:combo_state` 共 95 条（新增 `shimotsuki_mai` 与 `shimotsuki_mai_just`）；
    `shimotsuki:sakufuu` 刀定义解析出的 SA 为 `shimotsuki:shimotsuki_mai`；
  - 千本舞时间线模拟（持「朔风」的僵尸，1→36 tick）：普通版生成 6 把 `EntitySpiralSwords`（间隔 0/60/120/180/240/300，全部已触发齐射）、
    1 个 `EntityJudgementCut`、1 个 `EntitySlashEffect`；Just 版生成 14 把（8 把间隔 45° + 6 把间隔 60°，全部已触发齐射）、
    1 个 `EntityJudgementCut`、1 个 `EntitySlashEffect`，与设计一致。
- 绝对零度 SE + 霜域实测（同一专用服务端，临时探针已移除）：
  - `slashblade:special_effect` 共 2 条（本体 `wither_edge` + `shimotsuki:absolute_zero`），`level=30 / copiable=false / removable=true`；
  - 天霜刀定义同时带 `slashblade:wither_edge` 与 `shimotsuki:absolute_zero`；
  - 僵尸模拟 `HitEvent`：目标获得缓慢 + 虚弱 + `ticksFrozen=100`；`DoSlashEvent`：伤害 1.0 → 1.15；
  - 霜天万华时间线回归：仍生成 4 个 `EntityDrive` + 6 个 `EntitySlashEffect`，且 tick 16 后 `FrostDomain.activeCount()==1`；
  - 直接驱动霜域 80 tick：领域到期自动移除（count 0）；中心 3 格处僵尸 20.0 → 2.11 HP、带缓慢、`deltaMovement.x = -1.2`（被向中心拉）、`hurtMarked=true`；10 格外僵尸 20.0 → 20.0 且无缓慢（半径外不受影响）。
- 静态校验：`tools/validate.py` 通过（JSON 字段与 Codec 对照、枚举值、引用完整性、语言键（含自创 SE / SA 的 `se.*` / `slash_art.*` 键）、OBJ 索引/UV、PNG、jar 内容）。
- 未验证：**客户端渲染与操作手感未在游戏内目视确认**（模型朝向、贴图 UV 方向、SA 动作姿态/剑光颜色/打击感）。
  服务端不加载客户端模型与动作；建议在有图形环境时 `gradle runClient` 进游戏实测一次。
