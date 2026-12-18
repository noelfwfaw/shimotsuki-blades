package com.shimotsuki.blades.registry;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import com.shimotsuki.blades.ShimotsukiBlades;

import mods.flammpfeil.slashblade.capability.slashblade.BladeStateAccess;
import mods.flammpfeil.slashblade.capability.slashblade.ISlashBladeState;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * 冰轮·霜域 —— 霜天万华收招时在施术者原地留下的冰霜领域（80 tick，半径 6 格）。
 *
 * <p>由 {@link ServerTickEvent.Post} 驱动，状态全部放在静态列表里，不依赖自定义实体：</p>
 * <ul>
 *   <li>每 4 tick：把领域内的敌对生物往中心拉（距离 &lt; 0.6 格不再拉）；</li>
 *   <li>每 20 tick：刷新缓慢 II（45 tick）；</li>
 *   <li>每 20 tick：造成一次伤害（{@code 1 + 刀基础攻击 × 0.35}），结束时再爆发一次 1.5 倍伤害；</li>
 *   <li>每 2 tick：沿领域边缘撒一圈雪片，每 10 tick 在中心补一团雪雾；</li>
 *   <li>同一施术者同时只保留一个霜域（再次施放会替换旧的）；服务器停止时清空。</li>
 * </ul>
 */
@EventBusSubscriber(modid = ShimotsukiBlades.MODID)
public final class FrostDomain {

    public static final int DURATION_TICKS = 80;
    public static final float RADIUS = 6.0F;

    private static final int PULL_INTERVAL = 4;
    private static final double PULL_STRENGTH = 0.06D;
    private static final double PULL_LIFT = 0.02D;
    private static final int SLOW_INTERVAL = 20;
    private static final int SLOW_DURATION = 45;
    private static final int SLOW_AMPLIFIER = 1;
    private static final int DAMAGE_INTERVAL = 20;
    private static final double DAMAGE_PER_ATTACK = 0.35D;
    private static final float BURST_MULTIPLIER = 1.5F;

    private static final List<State> ACTIVE = new ArrayList<>();

    private FrostDomain() {
    }

    /** 单个霜域的运行时状态；只在服务端主线程访问。 */
    public static final class State {
        public final ServerLevel level;
        public final UUID ownerId;
        public final Vec3 center;
        public final int duration;
        public final float radius;
        public final float damage;
        public int age;

        State(ServerLevel level, UUID ownerId, Vec3 center, int duration, float radius, float damage) {
            this.level = level;
            this.ownerId = ownerId;
            this.center = center;
            this.duration = duration;
            this.radius = radius;
            this.damage = damage;
        }
    }

    /** 在施术者当前位置开启一个霜域（重复开启会替换同一施术者的旧霜域）。 */
    public static void open(LivingEntity user) {
        if (!(user.level() instanceof ServerLevel level)) {
            return;
        }
        float baseAttack = BladeStateAccess.of(user.getMainHandItem())
                .map(ISlashBladeState::getBaseAttackModifier)
                .orElse(1.0F);
        float damage = (float) (1.0D + baseAttack * DAMAGE_PER_ATTACK);
        ACTIVE.removeIf(s -> s.level == level && s.ownerId.equals(user.getUUID()));
        ACTIVE.add(new State(level, user.getUUID(), user.position(), DURATION_TICKS, RADIUS, damage));
        level.playSound(null, user.getX(), user.getY(), user.getZ(),
                SoundEvents.POWDER_SNOW_BREAK, SoundSource.PLAYERS, 1.0F, 0.6F);
        level.sendParticles(ParticleTypes.SNOWFLAKE, user.getX(), user.getY() + 0.5D, user.getZ(),
                40, 2.0D, 0.4D, 2.0D, 0.05D);
    }

    public static int activeCount() {
        return ACTIVE.size();
    }

    public static void clear() {
        ACTIVE.clear();
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        tickAll();
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        clear();
    }

    /** 推进所有霜域一 tick（公开以便服务端模拟测试直接调用）。 */
    public static void tickAll() {
        if (ACTIVE.isEmpty()) {
            return;
        }
        for (State s : new ArrayList<>(ACTIVE)) {
            s.age++;
            if (s.age % PULL_INTERVAL == 0) {
                pull(s);
            }
            if (s.age % SLOW_INTERVAL == 0) {
                slow(s);
            }
            if (s.age % 2 == 0) {
                particles(s);
            }
            if (s.age >= s.duration) {
                burst(s);
                ACTIVE.remove(s);
            } else if (s.age % DAMAGE_INTERVAL == 0) {
                damage(s, s.damage);
            }
        }
    }

    private static List<LivingEntity> targets(State s, float radius) {
        Entity owner = s.level.getEntity(s.ownerId);
        return s.level.getEntitiesOfClass(LivingEntity.class,
                new AABB(s.center, s.center).inflate(radius),
                e -> e.isAlive() && e != owner && !e.isSpectator());
    }

    private static void pull(State s) {
        for (LivingEntity e : targets(s, s.radius)) {
            Vec3 delta = s.center.subtract(e.position());
            if (delta.horizontalDistance() < 0.6D) {
                continue;
            }
            Vec3 dir = new Vec3(delta.x, 0.0D, delta.z).normalize();
            e.setDeltaMovement(e.getDeltaMovement().add(dir.scale(PULL_STRENGTH)).add(0.0D, PULL_LIFT, 0.0D));
            e.hurtMarked = true;
        }
    }

    private static void slow(State s) {
        for (LivingEntity e : targets(s, s.radius)) {
            e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, SLOW_DURATION, SLOW_AMPLIFIER, false, false));
        }
    }

    private static void damage(State s, float amount) {
        Entity owner = s.level.getEntity(s.ownerId);
        var source = owner instanceof ServerPlayer player
                ? s.level.damageSources().playerAttack(player)
                : s.level.damageSources().magic();
        for (LivingEntity e : targets(s, s.radius)) {
            e.invulnerableTime = 0;
            e.hurt(source, amount);
        }
    }

    private static void particles(State s) {
        int points = 10;
        double ringRadius = s.radius * 0.92D;
        for (int i = 0; i < points; i++) {
            double angle = (Math.PI * 2.0D / points) * i + s.age * 0.15D;
            double x = s.center.x + Math.cos(angle) * ringRadius;
            double z = s.center.z + Math.sin(angle) * ringRadius;
            s.level.sendParticles(ParticleTypes.SNOWFLAKE, x, s.center.y + 0.2D, z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
        }
        if (s.age % 10 == 0) {
            s.level.sendParticles(ParticleTypes.SNOWFLAKE, s.center.x, s.center.y + 0.8D, s.center.z,
                    24, s.radius * 0.6D, 0.4D, s.radius * 0.6D, 0.02D);
        }
    }

    private static void burst(State s) {
        damage(s, s.damage * BURST_MULTIPLIER);
        s.level.sendParticles(ParticleTypes.SNOWFLAKE, s.center.x, s.center.y + 0.5D, s.center.z,
                80, s.radius * 0.5D, 0.8D, s.radius * 0.5D, 0.08D);
        s.level.playSound(null, s.center.x, s.center.y, s.center.z,
                SoundEvents.GLASS_BREAK, SoundSource.PLAYERS, 1.0F, 0.7F);
    }
}
