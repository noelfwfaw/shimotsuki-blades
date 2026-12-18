package com.shimotsuki.blades.specialeffects;

import com.shimotsuki.blades.ShimotsukiBlades;
import com.shimotsuki.blades.registry.ShimotsukiSpecialEffects;

import mods.flammpfeil.slashblade.capability.slashblade.ISlashBladeState;
import mods.flammpfeil.slashblade.event.SlashBladeEvent;
import mods.flammpfeil.slashblade.registry.specialeffects.SpecialEffect;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;

/**
 * SE「绝对零度 / Absolute Zero」—— 天霜专属特殊效果（需求 30 级，不可复制，可移除）。
 *
 * <ul>
 *   <li>命中：给目标挂缓慢 II（4 秒）+ 虚弱 I（3 秒），并叠加冻结 tick，附带雪片粒子；</li>
 *   <li>斩击（{@code DoSlashEvent}）：斩击伤害 +15%，并有 25% 概率判定为暴击；</li>
 *   <li>持刀（{@code UpdateEvent}）：常驻抗性提升 I（不显示图标，持续刷新）。</li>
 * </ul>
 * 经验等级不足 {@link #REQUIRED_LEVEL} 时整个 SE 不生效（{@link SpecialEffect#isEffective}）。
 */
@EventBusSubscriber(modid = ShimotsukiBlades.MODID)
public class AbsoluteZero extends SpecialEffect {
    private static final int REQUIRED_LEVEL = 30;
    private static final float CRIT_CHANCE = 0.25F;
    private static final double SLASH_DAMAGE_MULTIPLIER = 1.15D;

    public AbsoluteZero() {
        super(REQUIRED_LEVEL, false, true);
    }

    /** 玩家按经验等级判定；非玩家（生物/测试）视为满级，便于在服务端模拟里走通逻辑。 */
    private static int levelOf(LivingEntity user) {
        return user instanceof Player player ? player.experienceLevel : Integer.MAX_VALUE;
    }

    private static boolean active(ISlashBladeState state, LivingEntity user) {
        return state.hasSpecialEffect(ShimotsukiSpecialEffects.ABSOLUTE_ZERO.getId())
                && SpecialEffect.isEffective(ShimotsukiSpecialEffects.ABSOLUTE_ZERO.get(), levelOf(user));
    }

    @SubscribeEvent
    public static void onHit(SlashBladeEvent.HitEvent event) {
        LivingEntity user = event.getUser();
        LivingEntity target = event.getTarget();
        if (user == null || target == null || user.level().isClientSide()) {
            return;
        }
        if (!active(event.getSlashBladeState(), user)) {
            return;
        }
        target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1, false, false));
        target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 60, 0, false, false));
        target.setTicksFrozen(Math.min(300, target.getTicksFrozen() + 100));
        if (user.level() instanceof ServerLevel server) {
            server.sendParticles(ParticleTypes.SNOWFLAKE,
                    target.getX(), target.getY() + target.getBbHeight() * 0.6D, target.getZ(),
                    12, 0.4D, 0.5D, 0.4D, 0.02D);
        }
    }

    @SubscribeEvent
    public static void onDoSlash(SlashBladeEvent.DoSlashEvent event) {
        LivingEntity user = event.getUser();
        if (user == null || user.level().isClientSide()) {
            return;
        }
        if (!active(event.getSlashBladeState(), user)) {
            return;
        }
        event.setDamage(event.getDamage() * SLASH_DAMAGE_MULTIPLIER);
        if (user.getRandom().nextFloat() < CRIT_CHANCE) {
            event.setCritical(true);
        }
    }

    @SubscribeEvent
    public static void onUpdate(SlashBladeEvent.UpdateEvent event) {
        if (!(event.getEntity() instanceof Player player) || player.level().isClientSide() || !event.isSelected()) {
            return;
        }
        if (!active(event.getSlashBladeState(), player)) {
            return;
        }
        if (!player.hasEffect(MobEffects.DAMAGE_RESISTANCE)) {
            player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 60, 0, false, false));
        }
    }
}
