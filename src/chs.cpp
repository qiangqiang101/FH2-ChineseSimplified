// FH2 CHS: Simplified Chinese for Forza Horizon 2 and Forza Horizon 2 Presents Fast & Furious.
//
// The game has Traditional Chinese (CHT) only. This gives it a Chinese font whose Traditional characters are drawn
// in their Simplified shapes, so the game's own text and other mods' zh-Hant text both show as Simplified, with no
// text changed. Only the CHT language uses this font (fontsettings.xml in media\ui\Fonts.zip), so the others stay
// as they are. The platform writes the font to its override folder; the game's files aren't touched.
//
// The fonts are made by tools/make_chs_font.py. Each game has its own list of characters, hence one font each.
#include "fh2mod.h"
#include "fh2mod_l10n.h"
#include "chs_l10n.inc"      // l10n/*.po, built in by platform/tools/l10n/po2inc.py
#include "resource.h"

#include <windows.h>

namespace {

constexpr char kFontPath[] = "ui/Fonts/DFYuanMedium-B5.vfont";

HMODULE this_dll() {
    HMODULE dll = nullptr;
    GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       reinterpret_cast<LPCWSTR>(&this_dll), &dll);
    return dll;
}

} // namespace

FH2MOD_EXPORT int fh2mod_init(const FH2ModApi* api) {
    if (api->api_version < 2) return 1;   // set_file

    FH2ModInfo info{};
    info.size             = sizeof info;
    info.name             = "FH2 CHS";
    info.version          = CHS_VERSION;
    info.github_repo      = "qiangqiang101/FH2-ChineseSimplified";
    info.platform_version = FH2MOD_PLATFORM_VERSION;
    info.check_updates    = 1;
    // L10N: what the mod does, on its page. zh_Hant is written in Traditional: this mod's font shows it as Simplified.
    info.description = FH2_TR_DESCRIPTION("Shows the game's Traditional Chinese, and other mods', in Simplified characters. "
                                          "Set the game's language to Traditional Chinese to use it.");
    FH2Mod* mod = api->register_mod(&info);
    if (!mod) return 1;
    FH2_ADD_TRANSLATIONS(api, mod, chs_translations);   // nothing before platform 2.9.0: English

    // Before API 14 the platform only ran for FH2.
    const bool ff      = api->api_version >= 14 && api->game() == FH2MOD_GAME_FF;
    const HMODULE dll  = this_dll();
    const HRSRC found  = FindResourceW(dll, MAKEINTRESOURCEW(ff ? IDR_FONT_FF : IDR_FONT_FH2), MAKEINTRESOURCEW(10));
    const HGLOBAL res  = found ? LoadResource(dll, found) : nullptr;
    const void* font   = res ? LockResource(res) : nullptr;
    if (!font) {
        api->log(mod, "the font isn't in the DLL");
        return 1;
    }
    // The platform's log says it was replaced, or why not.
    return api->set_file(mod, kFontPath, font, SizeofResource(dll, found)) ? 0 : 1;
}
