package com.shimotsuki.blades.registry;

import com.shimotsuki.blades.ShimotsukiBlades;

import mods.flammpfeil.slashblade.RegistryEvents;
import mods.flammpfeil.slashblade.SlashBlade;
import mods.flammpfeil.slashblade.ability.StunManager;
import mods.flammpfeil.slashblade.capability.slashblade.BladeStateAccess;
import mods.flammpfeil.slashblade.capability.slashblade.ISlashBladeState;
import mods.flammpfeil.slashblade.entity.EntitySpiralSwords;
import mods.flammpfeil.slashblade.registry.combo.ComboState;
import mods.flammpfeil.slashblade.slasharts.CircleSlash;
import mods.flammpfeil.slashblade.slasharts.Drive;
import mods.flammpfeil.slashblade.slasharts.JudgementCut;
import mods.flammpfeil.slashblade.util.AttackManager;
import mods.flammpfeil.slashblade.util.KnockBacks;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Combo states backing the addon's custom SlashArts.
 *
 * <p>Each SA points at one of these states; the state's timeline ({@code TimeLineTickAction})
 * drives the actual attacks tick by tick, reusing SlashBlade's public attack helpers.</p>
 */
public final class ShimotsukiComboStates {

    public static final DeferredRegister<ComboState> COMBO_STATES =
            DeferredRegister.create(ComboState.REGISTRY_KEY, ShimotsukiBlades.MODID);

    /**
     * 霜天万华: a three-wave fan, a four-hit spinning slash, then a vertical drive finisher.
     * <ul>
     *   <li>tick 2  : windup slash arc</li>
     *   <li>tick 3  : three frost waves fanned at about -20° / 0° / +20°</li>
     *   <li>tick 8-11: four circle slashes around the user</li>
     *   <li>tick 14 : second windup slash arc</li>
     *   <li>tick 15 : vertical drive finisher</li>
     *   <li>tick 16 : opens a {@link FrostDomain} (霜域) at the caster's position (80 ticks, radius 6)</li>
     *   <li>tick 30 : quick-sheath sound</li>
     * </ul>
     * Reuses the drive motion frames (1600-1659) from the base mod's {@code combostate/motion.vmd}.
     */
    public static final DeferredHolder<ComboState, ComboState> HYOURIN_REQUIEM = COMBO_STATES.register(
            "hyourin_requiem", ShimotsukiComboStates::buildHyourinRequiem);

    /**
     * 千本舞 (normal): six orbiting swords are summoned around the caster, fired outward in one
     * radial volley, then finished with a precise Judgement Cut.
     * <ul>
     *   <li>tick 2  : windup slash arc + summon 6 {@code EntitySpiralSwords} riding the caster</li>
     *   <li>tick 12 : fire all of them outward (radial volley)</li>
     *   <li>tick 18 : {@code JudgementCut.doJudgementCutJust} (precise cut)</li>
     *   <li>tick 28 : quick-sheath sound</li>
     * </ul>
     */
    public static final DeferredHolder<ComboState, ComboState> SHIMOTSUKI_MAI = COMBO_STATES.register(
            "shimotsuki_mai", () -> buildShimotsukiMai(false));

    /**
     * 千本舞 (just / 强化): eight swords in the first ring, a second ring of six, two volleys,
     * stronger per-sword damage and the same precise Judgement Cut finisher.
     * <ul>
     *   <li>tick 2  : windup slash arc + summon 8 spiral swords</li>
     *   <li>tick 10 : volley 1</li>
     *   <li>tick 12 : summon 6 more spiral swords</li>
     *   <li>tick 20 : volley 2</li>
     *   <li>tick 24 : precise Judgement Cut</li>
     *   <li>tick 30 : quick-sheath sound</li>
     * </ul>
     */
    public static final DeferredHolder<ComboState, ComboState> SHIMOTSUKI_MAI_JUST = COMBO_STATES.register(
            "shimotsuki_mai_just", () -> buildShimotsukiMai(true));

    private ShimotsukiComboStates() {
    }

    private static int bladeColor(LivingEntity user) {
        return BladeStateAccess.of(user.getMainHandItem())
                .map(ISlashBladeState::getColorCode)
                .orElse(0xFF3333FF);
    }

    /** Summons {@code count} spiral swords evenly spaced around the caster (same setup as the base mod). */
    private static void summonSpiralSwords(LivingEntity user, int count, double damage) {
        if (user.level().isClientSide()) {
            return;
        }
        int color = bladeColor(user);
        for (int i = 0; i < count; i++) {
            EntitySpiralSwords sword = new EntitySpiralSwords(RegistryEvents.SpiralSwords, user.level());
            sword.setPos(user.position());
            sword.setOwner(user);
            sword.setColor(color);
            sword.setRoll(0.0F);
            sword.setDamage(damage);
            sword.startRiding(user, true);
            sword.setDelay(360 / count * i);
            user.level().addFreshEntity(sword);
        }
        user.level().playSound(null, user.getX(), user.getY(), user.getZ(),
                SoundEvents.CHORUS_FRUIT_TELEPORT, SoundSource.PLAYERS, 0.2F, 1.45F);
    }

    /** Fires every spiral sword still riding the caster: each one shoots radially outward from its orbit slot. */
    private static void fireSpiralSwords(LivingEntity user) {
        if (user.level().isClientSide()) {
            return;
        }
        for (Entity passenger : user.getPassengers()) {
            if (passenger instanceof EntitySpiralSwords sword) {
                sword.doFire();
            }
        }
    }

    private static ComboState buildHyourinRequiem() {
        return ComboState.Builder.newInstance()
                .startAndEnd(1600, 1659)
                .priority(50)
                .speed(1.0F)
                .next(ComboState.TimeoutNext.buildFromFrame(30, entity -> SlashBlade.prefix("none")))
                .nextOfTimeout(entity -> SlashBlade.prefix("none"))
                .addTickAction(ComboState.TimeLineTickAction.getBuilder()
                        .put(2, user -> AttackManager.doSlash(user, -80F, Vec3.ZERO, false, false, 0.21F))
                        .put(3, user -> {
                            int color = bladeColor(user);
                            // Drive.doSlash's yRot goes straight into Vec3.yRot(), which takes RADIANS in 1.21.1.
                            // Negative values fan to the right, positive to the left (~20 degrees each side).
                            for (float yRot : new float[] {-0.35F, 0F, 0.35F}) {
                                Drive.doSlash(user, 90F, yRot, 20, color, Vec3.ZERO, false, 0.5D,
                                        KnockBacks.cancel, 1.1F);
                            }
                        })
                        .put(8, user -> CircleSlash.doCircleSlashAttack(user, 180F))
                        .put(9, user -> CircleSlash.doCircleSlashAttack(user, 90F))
                        .put(10, user -> CircleSlash.doCircleSlashAttack(user, 0F))
                        .put(11, user -> CircleSlash.doCircleSlashAttack(user, -90F))
                        .put(14, user -> AttackManager.doSlash(user, -80F, Vec3.ZERO, false, false, 0.21F))
                        .put(15, user -> Drive.doSlash(user, -90F, 0F, 10, bladeColor(user), Vec3.ZERO, false,
                                1.5D, KnockBacks.cancel, 2.0F))
                        .put(16, FrostDomain::open)
                        .put(30, AttackManager::playQuickSheathSoundAction)
                        .build())
                .addHitEffect(StunManager::setStun)
                .rotationKeyframe(8, 72F)
                .rotationKeyframe(9, 144F)
                .rotationKeyframe(10, 216F)
                .rotationKeyframe(11, 288F)
                .rotationKeyframe(12, 360F)
                .rotationKeyframe(13, 0F)
                .build();
    }

    private static ComboState buildShimotsukiMai(boolean just) {
        ComboState.Builder builder = ComboState.Builder.newInstance()
                .startAndEnd(1600, 1659)
                .priority(50)
                .speed(1.0F)
                .next(ComboState.TimeoutNext.buildFromFrame(30, entity -> SlashBlade.prefix("none")))
                .nextOfTimeout(entity -> SlashBlade.prefix("none"))
                .addHitEffect(StunManager::setStun)
                // spin while the swords are summoned
                .rotationKeyframe(2, 90F)
                .rotationKeyframe(3, 180F)
                .rotationKeyframe(4, 270F)
                .rotationKeyframe(5, 360F)
                .rotationKeyframe(6, 0F);
        if (just) {
            builder.addTickAction(ComboState.TimeLineTickAction.getBuilder()
                    .put(2, user -> {
                        AttackManager.doSlash(user, -80F, Vec3.ZERO, false, false, 0.21F);
                        summonSpiralSwords(user, 8, 1.6D);
                    })
                    .put(10, ShimotsukiComboStates::fireSpiralSwords)
                    .put(12, user -> summonSpiralSwords(user, 6, 1.6D))
                    .put(20, ShimotsukiComboStates::fireSpiralSwords)
                    .put(24, JudgementCut::doJudgementCutJust)
                    .put(30, AttackManager::playQuickSheathSoundAction)
                    .build());
        } else {
            builder.addTickAction(ComboState.TimeLineTickAction.getBuilder()
                    .put(2, user -> {
                        AttackManager.doSlash(user, -80F, Vec3.ZERO, false, false, 0.21F);
                        summonSpiralSwords(user, 6, 1.0D);
                    })
                    .put(12, ShimotsukiComboStates::fireSpiralSwords)
                    .put(18, JudgementCut::doJudgementCutJust)
                    .put(28, AttackManager::playQuickSheathSoundAction)
                    .build());
        }
        return builder.build();
    }
}
