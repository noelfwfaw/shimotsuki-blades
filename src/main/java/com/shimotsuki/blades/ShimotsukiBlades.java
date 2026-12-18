package com.shimotsuki.blades;

import com.shimotsuki.blades.registry.ShimotsukiComboStates;
import com.shimotsuki.blades.registry.ShimotsukiSlashArts;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;

/**
 * Entry point of the Shimotsuki Blades addon.
 *
 * <p>Blades themselves are data-driven ({@code data/shimotsuki/slashblade/named_blades/*.json}),
 * while custom SlashArts / combo states are registered here into SlashBlade: Resharped's
 * {@code slashblade:slash_arts} and {@code slashblade:combo_state} registries.</p>
 */
@Mod(ShimotsukiBlades.MODID)
public class ShimotsukiBlades {
    public static final String MODID = "shimotsuki";

    public ShimotsukiBlades(IEventBus modEventBus, ModContainer modContainer) {
        ShimotsukiSlashArts.SLASH_ARTS.register(modEventBus);
        ShimotsukiComboStates.COMBO_STATES.register(modEventBus);
    }
}
