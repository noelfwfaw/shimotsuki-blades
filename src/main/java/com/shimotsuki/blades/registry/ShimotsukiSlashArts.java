package com.shimotsuki.blades.registry;

import com.shimotsuki.blades.ShimotsukiBlades;

import mods.flammpfeil.slashblade.registry.combo.ComboState;
import mods.flammpfeil.slashblade.slasharts.SlashArts;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Custom SlashArts shipped by the Shimotsuki Blades addon.
 *
 * <p>Registered into SlashBlade: Resharped's own {@code slashblade:slash_arts} registry under
 * our namespace, so they behave exactly like built-in SAs (tooltips, SA spheres, JEI, ...).</p>
 */
public final class ShimotsukiSlashArts {

    public static final DeferredRegister<SlashArts> SLASH_ARTS =
            DeferredRegister.create(SlashArts.REGISTRY_KEY, ShimotsukiBlades.MODID);

    /** 霜天万华 / Frostsky Myriad — Hyourin's signature art. Costs 200 proud soul. */
    public static final DeferredHolder<SlashArts, SlashArts> HYOURIN_REQUIEM = SLASH_ARTS.register(
            "hyourin_requiem",
            () -> new SlashArts(entity -> ShimotsukiComboStates.HYOURIN_REQUIEM.getId())
                    .setProudSoulCost(200));

    /**
     * 千本舞 / Thousand Blades Dance — Sakufuu's signature art. Costs 180 proud soul.
     * Releasing inside the "just" timing window upgrades to the stronger two-volley version.
     */
    public static final DeferredHolder<SlashArts, SlashArts> SHIMOTSUKI_MAI = SLASH_ARTS.register(
            "shimotsuki_mai",
            () -> new SlashArts(entity -> ShimotsukiComboStates.SHIMOTSUKI_MAI.getId())
                    .setComboStateJust(entity -> ShimotsukiComboStates.SHIMOTSUKI_MAI_JUST.getId())
                    .setProudSoulCost(180));

    private ShimotsukiSlashArts() {
    }
}
