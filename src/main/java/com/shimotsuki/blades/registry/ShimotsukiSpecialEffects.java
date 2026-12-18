package com.shimotsuki.blades.registry;

import com.shimotsuki.blades.ShimotsukiBlades;
import com.shimotsuki.blades.specialeffects.AbsoluteZero;

import mods.flammpfeil.slashblade.registry.specialeffects.SpecialEffect;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Custom SpecialEffects (SE) shipped by the Shimotsuki Blades addon.
 *
 * <p>Registered into SlashBlade: Resharped's {@code slashblade:special_effect} registry under
 * our namespace; blades reference them via {@code properties.special_effects}.</p>
 */
public final class ShimotsukiSpecialEffects {

    public static final DeferredRegister<SpecialEffect> SPECIAL_EFFECTS =
            DeferredRegister.create(SpecialEffect.REGISTRY_KEY, ShimotsukiBlades.MODID);

    /** 绝对零度 / Absolute Zero — Tensou's exclusive SE (request level 30, not copiable, removable). */
    public static final DeferredHolder<SpecialEffect, SpecialEffect> ABSOLUTE_ZERO =
            SPECIAL_EFFECTS.register("absolute_zero", AbsoluteZero::new);

    private ShimotsukiSpecialEffects() {
    }
}
